"""Command line interface for Seqall."""
import argparse
import sys
from pathlib import Path

from . import __version__, env, genome, metadata, report, sra, utils


def build_ctx(args):
    ctx = argparse.Namespace()
    ctx.out = Path(getattr(args, 'out', None) or '.')
    ctx.state_file = ctx.out / 'seqall_state.json'
    ctx.retries = args.retries
    ctx.timeout = args.timeout
    ctx.threads = args.threads
    ctx.force = args.force
    ctx.channels = args.channels.split(',') if args.channels else None
    ctx.exclude = args.exclude.split(',') if args.exclude else None
    ctx.command = ' '.join(sys.argv)
    ctx.log_level = args.log_level
    ctx.max_parallel = getattr(args, 'max_parallel', 1)
    ctx.min_free = utils.parse_size(getattr(args, 'min_free', '1G')) or 0
    return ctx


def add_common(p):
    p.add_argument('-o', '--out', default='.', help='output directory (default: current)')
    p.add_argument('--retries', type=int, default=3, help='download retries (default 3)')
    p.add_argument('--timeout', type=int, default=3600, help='per-command timeout seconds')
    p.add_argument('--threads', type=int, default=4, help='threads for sra-tools')
    p.add_argument('--force', action='store_true', help='re-download even if already done')
    p.add_argument('--channels', help='comma list of channels in priority order (e.g. ena,sra-tools,aws)')
    p.add_argument('--exclude', help='comma list of channels to disable')
    p.add_argument('--log-level', default='INFO', help='DEBUG/INFO/WARNING/ERROR')
    p.add_argument('--log-file', help='also write logs to this file')
    p.add_argument('--max-parallel', type=int, default=1, help='parallel downloads (default 1; set >1 to enable multithreaded download)')
    p.add_argument('--min-free', default='1G', help='warn if free disk is below this, e.g. 1G/500M (used when size is unknown)')


def build_parser():
    ap = argparse.ArgumentParser(prog='seqall', description='Cross-platform NCBI data downloader.')
    ap.add_argument('--version', action='version', version='seqall %s' % __version__)
    sub = ap.add_subparsers(dest='cmd')

    pe = sub.add_parser('env', help='check / install environment')
    pe.add_argument('--install', action='store_true', help='attempt to install missing deps')

    pg = sub.add_parser('genome', help='download genomes by taxon/species/genus')
    add_common(pg)
    pg.add_argument('--taxon', required=True, help='species/genus name, taxon id, or comma list')
    pg.add_argument('--level', default='complete', help='assembly level: complete/chromosome/scaffold/contig/all (default complete)')
    pg.add_argument('--refseq', action='store_true', help='only RefSeq assemblies')
    pg.add_argument('--format', action='append', default=None, help='genome/protein/cds/rna/gff/gtf (repeatable; default genome)')
    pg.add_argument('--limit', type=int, default=500, help='max assemblies to resolve')

    ps = sub.add_parser('sra', help='download raw reads by BioSample/BioProject/run')
    add_common(ps)
    ps.add_argument('--id', help='a single BioSample/BioProject/run accession')
    ps.add_argument('--file', help='file with one id per line')

    pm = sub.add_parser('meta', help='fetch sample metadata')
    add_common(pm)
    pm.add_argument('--id', help='a single id')
    pm.add_argument('--file', help='file with one id per line')
    pm.add_argument('--format', default='json', choices=['json', 'csv', 'text'], help='output format')

    pc = sub.add_parser('check', help='pre-download environment check / preflight')
    add_common(pc)
    pc.add_argument('--kind', default='genome', choices=['genome', 'sra', 'meta'],
                    help='which kind of download to check for')
    pc.add_argument('--estimate', help='estimated total size needed, e.g. 5G')
    return ap


def main(argv=None):
    args = build_parser().parse_args(argv)
    if not getattr(args, 'cmd', None):
        build_parser().print_help()
        return 1
    if args.cmd == 'env':
        if args.install:
            return 0 if env.install_env() else 1
        env.check_env()
        return 0
    if args.cmd == 'check':
        utils.setup_logger(level=getattr(args, 'log_level', 'INFO'), log_file=getattr(args, 'log_file', None))
        ctx = build_ctx(args)
        estimated = utils.parse_size(args.estimate) or 0
        ok = env.preflight(ctx, args.kind, estimated)
        return 0 if ok else 2
    # commands that need logging / output
    utils.setup_logger(level=getattr(args, 'log_level', 'INFO'), log_file=getattr(args, 'log_file', None))
    ctx = build_ctx(args)
    try:
        if args.cmd == 'genome':
            ctx.taxon = args.taxon
            ctx.level = args.level
            ctx.refseq = args.refseq
            ctx.formats = args.format or ['genome']
            ctx.limit = args.limit
            genome.run_genome(ctx)
            return 0
        if args.cmd == 'sra':
            if not args.id and not args.file:
                print('ERROR: provide --id or --file', file=sys.stderr)
                return 2
            ctx.id = args.id
            ctx.file = args.file
            sra.run_sra(ctx)
            return 0
        if args.cmd == 'meta':
            if not args.id and not args.file:
                print('ERROR: provide --id or --file', file=sys.stderr)
                return 2
            ctx.id = args.id
            ctx.file = args.file
            ctx.format = args.format
            metadata.run_metadata(ctx)
            return 0
    except env.PreflightError as e:
        print('ERROR: %s' % e, file=sys.stderr)
        return 2
    return 0


if __name__ == '__main__':
    sys.exit(main())