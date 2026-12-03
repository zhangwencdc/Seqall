package seqall.ui;

import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JComboBox;
import javax.swing.JPanel;
import javax.swing.JTextField;
import javax.swing.JOptionPane;
import java.awt.FlowLayout;
import java.util.ArrayList;
import java.util.List;

public class MetaPanel extends JPanel {
    private final MainWindow app;
    private final JComboBox<String> inputType = new JComboBox<>(new String[]{"单个 ID", "ID 列表文件"});
    private final JTextField idOrFile = new JTextField(22);
    private final JComboBox<String> format = new JComboBox<>(new String[]{"json", "csv", "text"});
    private final JTextField out = new JTextField(22);

    public MetaPanel(MainWindow app) {
        this.app = app;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBorder(javax.swing.BorderFactory.createEmptyBorder(16, 16, 16, 16));
        setOpaque(false);
        add(Util.header("样本元数据 / Metadata"));
        add(Util.note("获取采样时间、地点、提交机构、样本类型、耐药结果等。"));
        add(Util.row("输入类型:", inputType));
        add(Util.row("编号 或 文件:", Util.browseFile(idOrFile)));
        add(Util.row("输出格式:", format));
        add(Util.row("输出目录:", Util.browseDir(out)));
        JPanel btns = new JPanel(new FlowLayout(FlowLayout.LEFT, 10, 6));
        btns.setOpaque(false);
        JButton run = new ModernButton("获取元数据");
        run.addActionListener(e -> run());
        btns.add(run);
        add(btns);
        add(Box.createVerticalGlue());
    }

    private void run() {
        String o = out.getText().trim();
        if (o.isEmpty()) o = app.getDefaultOut();
        String v = idOrFile.getText().trim();
        if (v.isEmpty()) {
            JOptionPane.showMessageDialog(this, "请填写编号或选择文件");
            return;
        }
        List<String> a = new ArrayList<>();
        a.add("meta");
        if (inputType.getSelectedItem().equals("ID 列表文件")) {
            a.add("--file");
        } else {
            a.add("--id");
        }
        a.add(v);
        a.add("--out");
        a.add(o);
        a.add("--format");
        a.add((String) format.getSelectedItem());
        app.runCommand(a, o, "meta");
    }
}