package seqall.ui;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.file.Files;
import java.nio.file.Paths;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import javax.swing.BorderFactory;
import javax.swing.Box;
import javax.swing.JButton;
import javax.swing.JFileChooser;
import javax.swing.JLabel;
import javax.swing.JPanel;
import javax.swing.JTextField;
import java.awt.BorderLayout;
import java.awt.Dimension;
import java.awt.Insets;
import java.io.File;
import java.awt.event.ActionEvent;
import java.awt.event.ActionListener;

public final class Util {

    public static List<String> detectLauncher() {
        String[] candidates = {"seqall", "python3 -m seqall", "python -m seqall"};
        for (String c : candidates) {
            List<String> cmd = new ArrayList<>(Arrays.asList(c.split(" ")));
            cmd.add("--version");
            if (runQuiet(cmd)) {
                return new ArrayList<>(Arrays.asList(c.split(" ")));
            }
        }
        return new ArrayList<>(Arrays.asList("python3", "-m", "seqall"));
    }

    private static boolean runQuiet(List<String> cmd) {
        try {
            ProcessBuilder pb = new ProcessBuilder(cmd);
            pb.redirectErrorStream(true);
            Process p = pb.start();
            p.waitFor();
            return p.exitValue() == 0;
        } catch (Exception e) {
            return false;
        }
    }

    public static Map<String, String> readReportSummary(String dir) {
        Map<String, String> m = new HashMap<>();
        if (dir == null || dir.isEmpty()) return m;
        java.nio.file.Path p = Paths.get(dir, "seqall_report_latest.json");
        if (!Files.exists(p)) return m;
        try {
            String json = new String(Files.readAllBytes(p), "UTF-8");
            m.put("planned", grabInt(json, "planned"));
            m.put("success", grabInt(json, "success"));
            m.put("failed", grabInt(json, "failed"));
            m.put("skipped", grabInt(json, "skipped"));
            m.put("total_human", grabStr(json, "total_human"));
        } catch (Exception e) {
        }
        return m;
    }

    private static String grabInt(String json, String key) {
        int i = json.indexOf("\"" + key + "\"");
        if (i < 0) return "";
        int c = json.indexOf(":", i);
        if (c < 0) return "";
        int s = c + 1;
        while (s < json.length() && Character.isWhitespace(json.charAt(s))) s++;
        int e = s;
        while (e < json.length()) {
            int d = json.charAt(e);
            if (d < 48 || d > 57) break;
            e++;
        }
        return json.substring(s, e);
    }

    private static String grabStr(String json, String key) {
        int i = json.indexOf("\"" + key + "\"");
        if (i < 0) return "";
        int c = json.indexOf(":", i);
        if (c < 0) return "";
        int q1 = json.indexOf("\"", c);
        if (q1 < 0) return "";
        int q2 = json.indexOf("\"", q1 + 1);
        if (q2 < 0) return "";
        return json.substring(q1 + 1, q2);
    }

    public static JPanel row(String label, javax.swing.JComponent comp) {
        JPanel p = new JPanel(new BorderLayout(10, 10));
        JLabel l = new JLabel(label);
        l.setForeground(Theme.TEXT_DIM);
        l.setPreferredSize(new Dimension(96, 24));
        p.add(l, BorderLayout.WEST);
        p.add(comp, BorderLayout.CENTER);
        p.setOpaque(false);
        return p;
    }

    public static JLabel header(String t) {
        JLabel l = new JLabel(t);
        l.setFont(Theme.TITLE);
        l.setForeground(Theme.ACCENT);
        l.setBorder(BorderFactory.createEmptyBorder(0, 0, 10, 0));
        return l;
    }

    public static JLabel note(String t) {
        JLabel l = new JLabel(t);
        l.setFont(Theme.UI);
        l.setForeground(Theme.TEXT_DIM);
        l.setBorder(BorderFactory.createEmptyBorder(2, 0, 2, 0));
        return l;
    }

    public static List<String> args(String... a) {
        List<String> l = new ArrayList<>();
        for (String s : a) l.add(s);
        return l;
    }

    public static JPanel browseDir(final JTextField tf) {
        JPanel p = new JPanel(new BorderLayout(6, 6));
        p.setOpaque(false);
        p.add(tf, BorderLayout.CENTER);
        p.add(browseBtn(new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                JFileChooser fc = new JFileChooser();
                fc.setFileSelectionMode(JFileChooser.DIRECTORIES_ONLY);
                if (fc.showOpenDialog(null) == JFileChooser.APPROVE_OPTION) {
                    tf.setText(fc.getSelectedFile().getAbsolutePath());
                }
            }
        }), BorderLayout.EAST);
        return p;
    }

    public static JPanel browseFile(final JTextField tf) {
        JPanel p = new JPanel(new BorderLayout(6, 6));
        p.setOpaque(false);
        p.add(tf, BorderLayout.CENTER);
        p.add(browseBtn(new ActionListener() {
            public void actionPerformed(ActionEvent e) {
                JFileChooser fc = new JFileChooser();
                if (fc.showOpenDialog(null) == JFileChooser.APPROVE_OPTION) {
                    tf.setText(fc.getSelectedFile().getAbsolutePath());
                }
            }
        }), BorderLayout.EAST);
        return p;
    }

    private static JButton browseBtn(ActionListener al) {
        ModernButton b = new ModernButton("浏览", Theme.PANEL2, Theme.BORDER);
        b.setMargin(new Insets(4, 10, 4, 10));
        b.addActionListener(al);
        return b;
    }
}