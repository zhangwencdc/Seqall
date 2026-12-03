package seqall.ui;

import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JPanel;
import javax.swing.JTextField;
import java.awt.FlowLayout;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

public class SettingsPanel extends JPanel {
    private final MainWindow app;
    private final JTextField launcherField;
    private final JTextField outField;

    public SettingsPanel(MainWindow app) {
        this.app = app;
        setLayout(new BoxLayout(this, BoxLayout.Y_AXIS));
        setBorder(javax.swing.BorderFactory.createEmptyBorder(16, 16,16, 16));
        setOpaque(false);
        add(Util.header("设置 / Settings"));
        launcherField = new JTextField(String.join(" ", app.getLauncher()), 26);
        outField = new JTextField(app.getDefaultOut(), 26);
        JPanel launchRow = new JPanel(new java.awt.BorderLayout(6, 6));
        launchRow.setOpaque(false);
        launchRow.add(launcherField, java.awt.BorderLayout.CENTER);
        JButton detect = new ModernButton("自动检测", Theme.PANEL2, Theme.BORDER);
        detect.setMargin(new java.awt.Insets(4, 10, 4, 10));
        detect.addActionListener(e -> launcherField.setText(String.join(" ", Util.detectLauncher())));
        launchRow.add(detect, java.awt.BorderLayout.EAST);
        add(Util.row("启动命令:", launchRow));
        add(Util.row("默认输出目录:", Util.browseDir(outField)));
        add(Util.note("启动命令示例：seqall   或   python3 -m seqall   或   python -m seqall"));
        JPanel btns = new JPanel(new FlowLayout(FlowLayout.LEFT, 10, 6));
        btns.setOpaque(false);
        JButton save = new ModernButton("保存并检测");
        save.addActionListener(e -> {
            app.setLauncher(new ArrayList<>(Arrays.asList(launcherField.getText().trim().split(" "))));
            app.setDefaultOut(outField.getText().trim());
            app.saveSettings();
            app.runCommand(Util.args("env"), null, null);
        });
        btns.add(save);
        add(btns);
        add(Box.createVerticalGlue());
    }
}