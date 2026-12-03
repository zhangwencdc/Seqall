package seqall.ui;

import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JLabel;
import javax.swing.JPanel;

public class AboutPanel extends JPanel {
    public AboutPanel() {
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBorder(javax.swing.BorderFactory.createEmptyBorder(16, 16, 16, 16));
        setOpaque(false);
        add(Util.header("关于 Seqall"));
        add(Util.note("Seqall 是一个跨平台（Windows / Linux）的 NCBI 数据下载工具。"));
        add(Util.note("功能："));
        add(Util.note("  1. 按物种 / 属 / 分类号下载基因组（支持格式与组装状态过滤）"));
        add(Util.note("  2. 按 BioSample / BioProject 下载原始测序数据（fastq.gz）"));
        add(Util.note("  3. 获取样本元数据（采样时间、地点、机构、类型、耐药等）"));
        add(Util.note("  4. 多渠道下载，自动切换，优先最快通道"));
        add(Util.note("  5. 自动生成工作报告"));
        add(Util.note("  6. 环境检查与依赖自动安装"));
        add(Util.note("  7. 中断后可续传"));
        add(Util.note("本界面通过调用 Python 命令行工具 seqall 实现。"));
        add(Box.createVerticalGlue());
    }
}