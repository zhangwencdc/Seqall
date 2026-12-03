package seqall.ui;

import javax.swing.JPanel;
import javax.swing.JScrollPane;
import javax.swing.JTextArea;
import javax.swing.SwingUtilities;
import java.awt.BorderLayout;
import java.awt.Color;

public class LogConsole extends JPanel {
    private final JTextArea area;

    public LogConsole() {
        super(new BorderLayout());
        area = new JTextArea();
        area.setEditable(false);
        area.setFont(Theme.MONO);
        area.setBackground(new Color(6, 10, 18));
        area.setForeground(Theme.TEXT);
        area.setLineWrap(true);
        area.setWrapStyleWord(true);
        JScrollPane scroll = new JScrollPane(area);
        scroll.setBorder(null);
        add(scroll, BorderLayout.CENTER);
    }

    public void log(final String line) {
        SwingUtilities.invokeLater(new Runnable() {
            public void run() {
                area.append(line + System.lineSeparator());
                area.setCaretPosition(area.getDocument().getLength());
            }
        });
    }

    public void clear() {
        SwingUtilities.invokeLater(new Runnable() {
            public void run() { area.setText(""); }
        });
    }
}