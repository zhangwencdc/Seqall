package seqall.ui;

import java.awt.Color;
import java.awt.Cursor;
import java.awt.Graphics;
import java.awt.Graphics2D;
import java.awt.GraphicsDevice;
import java.awt.GradientPaint;
import java.awt.Insets;
import java.awt.RenderingHints;
import java.awt.event.MouseAdapter;
import java.awt.event.MouseEvent;
import javax.swing.JButton;

public class ModernButton extends JButton {
    private boolean hover = false;
    private final Color base;
    private final Color hoverColor;

    public ModernButton(String text) {
        this(text, Theme.ACCENT, new Color(14, 116, 144));
    }

    public ModernButton(String text, Color base, Color hoverColor) {
        super(text);
        this.base = base;
        this.hoverColor = hoverColor;
        setOpaque(false);
        setContentAreaFilled(false);
        setBorderPainted(false);
        setFocusPainted(false);
        setForeground(Theme.TEXT);
        setFont(Theme.UI);
        setCursor(new Cursor(Cursor.HAND_CURSOR));
        setMargin(new Insets(8, 18, 8, 18));
        addMouseListener(new MouseAdapter() {
            public void mouseEntered(MouseEvent e) { hover = true; repaint(); }
            public void mouseExited(MouseEvent e) { hover = false; repaint(); }
        });
    }

    protected void paintComponent(Graphics g) {
        Graphics2D g2 = (Graphics2D) g.create();
        g2.setRenderingHint(RenderingHints.KEY_ANTIALIASING, RenderingHints.VALUE_ANTIALIAS_ON);
        int w = getWidth();
        int h = getHeight();
        Color c = hover ? hoverColor : base;
        g2.setColor(c);
        g2.fillRoundRect(0, 0, w, h, 10, 10);
        g2.setColor(new Color(255, 255, 255, 28));
        g2.drawRoundRect(1, 1, w - 2, h - 2, 10, 10);
        g2.dispose();
        super.paintComponent(g);
    }
}