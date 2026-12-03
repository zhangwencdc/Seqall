package seqall.ui;

import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JComboBox;
import javax.swing.JPanel;
import javax.swing.JSpinner;
import javax.swing.JTextField;
import javax.swing.JOptionPane;
import java.awt.FlowLayout;
import java.util.ArrayList;
import java.util.List;

public class SraPanel extends JPanel {
    private final MainWindow app;
    private final JComboBox<String> inputType = new JComboBox<>(new String[]{"单个 ID", "ID 列表文件"});
    private final JTextField idOrFile = new JTextField(22);
    private final JTextField out = new JTextField(22);
    private final JTextField channels = new JTextField(20);
    private final JTextField exclude = new JTextField(20);
    private final JSpinner parallel = new JSpinner(new javax.swing.SpinnerNumberModel(1, 1, 16, 1));

    public SraPanel(MainWindow app) {
        this.app = app;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBorder(javax.swing.BorderFactory.createEmptyBorder(16, 16, 16, 16));
        setOpaque(false);
        add(Util.header("原始数据下载 / SRA"));
        add(Util.note("支持 BioSample / BioProject / SRA run 编号，或包含编号列表的文件。"));
        add(Util.row("输入类型:", inputType));
        add(Util.row("编号 或 文件:", Util.browseFile(idOrFile)));
        add(Util.row("输出目录:", Util.browseDir(out)));
        add(Util.row("渠道顺序:", channels));
        add(Util.row("禁用渠道:", exclude));
        add(Util.row("并行数:", parallel));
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
        String v = idOrFile.getText().trim();
        List<String> a = new ArrayList<>();
        if (preflightOnly) {
            a.add("check");
            a.add("--kind");
            a.add("sra");
            a.add("--out");
            a.add(o);
        } else {
            a.add("sra");
            if (v.isEmpty()) {
                JOptionPane.showMessageDialog(this, "请填写编号或选择文件");
                return;
            }
            if (inputType.getSelectedItem().equals("ID 列表文件")) {
                a.add("--file");
            } else {
                a.add("--id");
            }
            a.add(v);
            a.add("--out");
            a.add(o);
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
        }
        app.runCommand(a, o, "sra");
    }
}