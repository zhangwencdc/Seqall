package seqall.ui;

import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JCheckBox;
import javax.swing.JComboBox;
import javax.swing.JPanel;
import javax.swing.JSpinner;
import javax.swing.JTextField;
import javax.swing.JOptionPane;
import java.awt.FlowLayout;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

public class GenomePanel extends JPanel {
    private final MainWindow app;
    private final JTextField taxon = new JTextField(22);
    private final JComboBox<String> level = new JComboBox<>(new String[]{"complete", "chromosome", "scaffold", "contig", "all"});
    private final JCheckBox refseq = new JCheckBox("仅 RefSeq");
    private final Map<String, JCheckBox> fmts = new LinkedHashMap<>();
    private final JTextField out = new JTextField(22);
    private final JTextField channels = new JTextField(20);
    private final JTextField exclude = new JTextField(20);
    private final JSpinner parallel = new JSpinner(new javax.swing.SpinnerNumberModel(1, 1, 16, 1));
    private final JTextField minfree = new JTextField("1G", 8);

    public GenomePanel(MainWindow app) {
        this.app = app;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBorder(javax.swing.BorderFactory.createEmptyBorder(16, 16, 16, 16));
        setOpaque(false);
        add(Util.header("基因组下载 / Genome"));
        add(Util.row("物种/属/分类号:", taxon));
        add(Util.row("组装水平:", level));
        add(Util.row("RefSeq 过滤:", refseq));
        JPanel fmtBox = new JPanel(new FlowLayout(FlowLayout.LEFT, 6, 2));
        fmtBox.setOpaque(false);
        for (String f : new String[]{"genome", "protein", "cds", "rna", "gff", "gtf"}) {
            JCheckBox cb = new JCheckBox(f);
            if (f.equals("genome")) cb.setSelected(true);
            cb.setForeground(Theme.TEXT);
            fmts.put(f, cb);
            fmtBox.add(cb);
        }
        add(Util.row("格式:", fmtBox));
        add(Util.row("输出目录:", Util.browseDir(out)));
        add(Util.row("渠道顺序:", channels));
        add(Util.row("禁用渠道:", exclude));
        add(Util.row("并行数:", parallel));
        add(Util.row("最小空闲空间:", minfree));
        add(Util.note("渠道顺序示例：ena,sra-tools,aws；禁用示例：aws"));
        JPanel btns = new JPanel(new FlowLayout(FlowLayout.LEFT, 10, 6));
        btns.setOpaque(false);
        JButton run = new ModernButton("开始下载");
        JButton pre = new ModernButton("仅环境预检", Theme.ACCENT2, new java.awt.Color(76, 29, 149));
        run.addActionListener(e -> run(false));
        pre.addActionListener(e -> run(true));
        btns.add(run);
        btns.add(pre);
        add(btns);
        add(Box.createVerticalGlue());
    }

    private void run(boolean preflightOnly) {
        String o = out.getText().trim();
        if (o.isEmpty()) o = app.getDefaultOut();
        List<String> a = new ArrayList<>();
        if (preflightOnly) {
            a.add("check");
            a.add("--kind");
            a.add("genome");
            a.add("--out");
            a.add(o);
        } else {
            a.add("genome");
            String t = taxon.getText().trim();
            if (t.isEmpty()) {
                JOptionPane.showMessageDialog(this, "请填写 物种 / 属 / 分类号");
                return;
            }
            a.add("--taxon");
            a.add(t);
            a.add("--level");
            a.add((String) level.getSelectedItem());
            a.add("--out");
            a.add(o);
            if (refseq.isSelected()) a.add("--refseq");
            for (Map.Entry<String, JCheckBox> e : fmts.entrySet()) {
                if (e.getValue().isSelected()) {
                    a.add("--format");
                    a.add(e.getKey());
                }
            }
            if (!channels.getText().trim().isEmpty()) {
                a.add("--channels");
                a.add(channels.getText().trim());
            }
            if (!exclude.getText().trim().isEmpty()) {
                a.add("--exclude");
                a.add(exclude.getText().trim());
            }
            a.add("--max-parallel");
            a.add(String.valueOf(parallel.getValue()));
            a.add("--min-free");
            a.add(minfree.getText().trim());
        }
        app.runCommand(a, o, "genome");
    }
}