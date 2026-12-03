package seqall.ui;

import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.BoxLayout;
import javax.swing.JButton;
import javax.swing.JFrame;
import javax.swing.JLabel;
import javax.swing.JOptionPane;
import javax.swing.JPanel;
import javax.swing.JSplitPane;
import java.awt.BorderLayout;
import java.awt.CardLayout;
import java.awt.Color;
import java.awt.Dimension;
import java.awt.GradientPaint;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.RenderingHints;
import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.Map;
import java.util.Properties;

public class MainWindow extends JFrame {
    private final LogConsole console = new LogConsole();
    private final JButton stopBtn = new JButton("停止");
    private final JLabel runStatus = new JLabel("空闲");
    private CommandRunner runner;
    private List<String> launcher;
    private String defaultOut = System.getProperty("user.home") + File.separator + "seqall_output";
    private final CardLayout cards = new CardLayout();
    private final JPanel cardPanel = new JPanel(cards);
    private final List<ModernButton> navButtons = new ArrayList<>();

    public MainWindow() {
        super("Seqall - NCBI 数据下载控制台");
        launcher = loadLauncher();
        setDefaultCloseOperation(EXIT_ON_CLOSE);
        setSize(1000, 680);
        setLocationRelativeTo(null);
        buildUI();
    }

    private void buildUI() {
        setLayout(new BorderLayout());
        add(new HeaderPanel(), BorderLayout.NORTH);

        JPanel body = new JPanel(new BorderLayout(0, 0));
        body.setBackground(Theme.BG);
        JPanel side = new JPanel();
        side.setLayout(new BoxLayout(side, BoxLayout.Y_AXIS));
        side.setBackground(Theme.BG2);
        side.setBorder(BorderFactory.createEmptyBorder(14, 10, 14, 10));
        side.setPreferredSize(new Dimension(168, 0));
        navButtons.clear();
        addNav(side, "环境检查", "env", new EnvPanel(this));
        addNav(side, "基因组下载", "genome", new GenomePanel(this));
        addNav(side, "原始数据 SRA", "sra", new SraPanel(this));
        addNav(side, "样本元数据", "meta", new MetaPanel(this));
        addNav(side, "设置", "settings", new SettingsPanel(this));
        addNav(side, "关于", "about", new AboutPanel());
        side.add(Box.createVerticalGlue());
        body.add(side, BorderLayout.WEST);
        body.add(cardPanel, BorderLayout.CENTER);

        JPanel consolePanel = new JPanel(new BorderLayout(0, 0));
        consolePanel.setBackground(Theme.BG);
        JPanel bar = new JPanel(new BorderLayout(8, 8));
        bar.setBackground(Theme.BG2);
        bar.setBorder(BorderFactory.createEmptyBorder(6, 10, 6, 10));
        JLabel t = new JLabel("运行日志 / Console");
        t.setForeground(Theme.TEXT_DIM);
        t.setFont(Theme.UI);
        bar.add(t, BorderLayout.WEST);
        runStatus.setForeground(Theme.OK);
        runStatus.setFont(Theme.UI);
        bar.add(runStatus, BorderLayout.CENTER);
        JPanel right = new JPanel(new java.awt.FlowLayout(java.awt.FlowLayout.RIGHT, 8, 0));
        right.setOpaque(false);
        stopBtn.setEnabled(false);
        stopBtn.addActionListener(e -> stop());
        stopBtn.setBackground(Theme.ERR);
        stopBtn.setForeground(Color.WHITE);
        stopBtn.setBorder(BorderFactory.createEmptyBorder(4, 14, 4, 14));
        JButton clearBtn = new JButton("清空");
        clearBtn.setBackground(Theme.PANEL2);
        clearBtn.setForeground(Theme.TEXT);
        clearBtn.setBorder(BorderFactory.createEmptyBorder(4, 14, 4, 14));
        clearBtn.addActionListener(e -> console.clear());
        right.add(clearBtn);
        right.add(stopBtn);
        bar.add(right, BorderLayout.EAST);
        consolePanel.add(bar, BorderLayout.NORTH);
        consolePanel.add(console, BorderLayout.CENTER);

        JSplitPane split = new JSplitPane(JSplitPane.VERTICAL_SPLIT, body, consolePanel);
        split.setDividerLocation(470);
        split.setBorder(null);
        split.setBackground(Theme.BG);
        add(split, BorderLayout.CENTER);

        cards.show(cardPanel, "env");
        navButtons.get(0).setForeground(Theme.ACCENT);
    }

    private void addNav(JPanel side, String name, String key, JPanel panel) {
        ModernButton b = new ModernButton(name, Theme.PANEL2, Theme.BORDER);
        b.setFont(Theme.UI);
        b.setForeground(Theme.TEXT);
        b.setMargin(new java.awt.Insets(10, 12, 10, 12));
        b.setHorizontalAlignment(JButton.LEFT);
        b.setMaximumSize(new Dimension(150, 44));
        final int idx = navButtons.size();
        b.addActionListener(e -> {
            cards.show(cardPanel, key);
            for (int i = 0; i < navButtons.size(); i++) {
                navButtons.get(i).setForeground(i == idx ? Theme.ACCENT : Theme.TEXT);
            }
        });
        navButtons.add(b);
        side.add(b);
        side.add(Box.createVerticalStrut(8));
        cardPanel.add(panel, key);
    }

    public void runCommand(List<String> args, String outDir, String tabLabel) {
        if (runner != null && !runner.isDone()) runner.stop();
        List<String> cmd = new ArrayList<>(launcher);
        cmd.addAll(args);
        console.log(">>> " + String.join(" ", cmd));
        setRunning(true);
        final String od = outDir;
        runner = new CommandRunner(cmd, s -> console.log(s), ok -> {
            setRunning(false);
            if (ok && tabLabel != null && od != null) {
                Map<String, String> m = Util.readReportSummary(od);
                if (!m.isEmpty()) showSummary(tabLabel, m);
            }
        });
        runner.execute();
    }

    private void setRunning(boolean running) {
        stopBtn.setEnabled(running);
        runStatus.setText(running ? "运行中 ..." : "空闲");
        runStatus.setForeground(running ? Theme.WARN : Theme.OK);
    }

    private void stop() {
        if (runner != null) runner.stop();
        console.log(">>> 已发送停止信号");
    }

    private void showSummary(String tab, Map<String, String> m) {
        StringBuilder sb = new StringBuilder();
        sb.append(tab).append(" 任务完成").append(System.lineSeparator());
        sb.append("计划: ").append(m.getOrDefault("planned", "?")).append(System.lineSeparator());
        sb.append("成功: ").append(m.getOrDefault("success", "?")).append(System.lineSeparator());
        sb.append("失败: ").append(m.getOrDefault("failed", "?")).append(System.lineSeparator());
        sb.append("跳过(已完成): ").append(m.getOrDefault("skipped", "?")).append(System.lineSeparator());
        sb.append("总数据量: ").append(m.getOrDefault("total_human", "?"));
        JOptionPane.showMessageDialog(this, sb.toString(), "运行报告", JOptionPane.INFORMATION_MESSAGE);
    }

    public String getDefaultOut() { return defaultOut; }
    public void setDefaultOut(String s) { defaultOut = s; }
    public List<String> getLauncher() { return launcher; }
    public void setLauncher(List<String> l) { launcher = l; }

    private List<String> loadLauncher() {
        List<String> l = Util.detectLauncher();
        Properties p = loadProps();
        if (p.containsKey("launcher")) {
            l = new ArrayList<>(Arrays.asList(p.getProperty("launcher").split(" ")));
        }
        if (p.containsKey("defaultOut")) {
            defaultOut = p.getProperty("defaultOut");
        }
        return l;
    }

    private Properties loadProps() {
        Properties p = new Properties();
        java.nio.file.Path path = propsPath();
        if (java.nio.file.Files.exists(path)) {
            try {
                p.load(new java.io.FileInputStream(path.toFile()));
            } catch (Exception e) {
                // ignore
            }
        }
        return p;
    }

    public void saveSettings() {
        try {
            Properties p = new Properties();
            p.setProperty("launcher", String.join(" ", launcher));
            p.setProperty("defaultOut", defaultOut);
            p.store(new java.io.FileOutputStream(propsPath().toFile()), "seqall-gui");
        } catch (Exception e) {
            console.log(">>> 保存设置失败: " + e.getMessage());
        }
    }

    private java.nio.file.Path propsPath() {
        return java.nio.file.Paths.get(System.getProperty("user.home"), ".seqall_gui.properties");
    }

    private static class HeaderPanel extends JPanel {
        protected void paintComponent(Graphics g) {
            Graphics2D g2 = (Graphics2D) g.create();
            g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
            GradientPaint gp = new GradientPaint(0, 0, Theme.BG2, 0, getHeight(), Theme.BG);
            g2.setColor(Theme.BG2);
            g2.fillRect(0, 0, getWidth(), getHeight());
            g2.setPaint(gp);
            g2.fillRect(0, 0, 6, getHeight());
            g2.setColor(Theme.ACCENT);
            g2.fillRect(0, getHeight() - 2, getWidth(), 2);
            g2.dispose();
        }

        HeaderPanel() {
            setLayout(new java.awt.FlowLayout(java.awt.FlowLayout.LEFT, 18, 14));
            setPreferredSize(new Dimension(0, 64));
            JLabel title = new JLabel("Seqall");
            title.setFont(Theme.BIG);
            title.setForeground(Theme.ACCENT);
            add(title);
            JLabel sub = new JLabel("NCBI 基因组 / 测序数据 / 元数据  可视化控制台");
            sub.setFont(Theme.UI);
            sub.setForeground(Theme.TEXT_DIM);
            add(sub);
        }
    }
}