package seqall.ui;

import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JPanel;
import java.awt.FlowLayout;

public class EnvPanel extends JPanel {
    private final MainWindow app;

    public EnvPanel(MainWindow app) {
        this.app = app;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBorder(javax.swing.BorderFactory.createEmptyBorder(16, 16, 16, 16));
        setOpaque(false);
        add(Util.header("环境检查 / Environment"));
        add(Util.note("检查 Python 解释器与可选依赖（datasets / sra-tools / curl）的状态。"));
        add(Util.note("若缺少必需依赖，可点击下方按钮尝试自动安装（conda 优先，其次 apt / winget）。"));
        add(javax.swing.Box.createVerticalStrut(8));
        JPanel btns = new JPanel(new FlowLayout(FlowLayout.LEFT, 10, 6));
        btns.setOpaque(false);
        JButton a = new ModernButton("检查依赖");
        JButton b = new ModernButton("安装依赖", Theme.ACCENT2, new java.awt.Color(76, 29, 149));
        a.addActionListener(e -> app.runCommand(Util.args("env"), null, null));
        b.addActionListener(e -> app.runCommand(Util.args("env", "--install"), null, null));
        btns.add(a);
        btns.add(b);
        add(btns);
        add(Box.createVerticalGlue());
    }
}