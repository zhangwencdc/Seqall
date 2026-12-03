package seqall.ui;

import javax.swing.JFrame;
import javax.swing.SwingUtilities;
import javax.swing.UIManager;
import java.awt.Color;
import java.awt.Font;

public class Main {
    public static void main(String[] args) {
        try {
            UIManager.setLookAndFeel(UIManager.getCrossPlatformLookAndFeelClassName());
            UIManager.put("TextField.background", Theme.PANEL);
            UIManager.put("TextField.foreground", Theme.TEXT);
            UIManager.put("TextField.caretForeground", Theme.ACCENT);
            UIManager.put("ComboBox.background", Theme.PANEL);
            UIManager.put("ComboBox.foreground", Theme.TEXT);
            UIManager.put("ComboBox.selectionBackground", Theme.PANEL2);
            UIManager.put("ComboBox.selectionForeground", Theme.TEXT);
            UIManager.put("CheckBox.foreground", Theme.TEXT);
            UIManager.put("TextArea.background", new Color(6, 10, 18));
            UIManager.put("TextArea.foreground", Theme.TEXT);
            UIManager.put("Panel.background", Theme.BG);
            UIManager.put("OptionPane.background", Theme.PANEL);
            UIManager.put("OptionPane.messageForeground", Theme.TEXT);
            UIManager.put("OptionPane.foreground", Theme.TEXT);
            UIManager.put("TitledBorder.titleColor", Theme.TEXT_DIM);
        } catch (Exception e) {
            // fall back to default look and feel
        }
        SwingUtilities.invokeLater(new Runnable() {
            public void run() {
                JFrame f = new MainWindow();
                f.setVisible(true);
            }
        });
    }
}