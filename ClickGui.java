package dev.lumen;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.input.MouseButtonEvent;
import net.minecraft.network.chat.Component;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.ArrayList;

/** Меню модулей. Рамки HUD-элементов можно перетаскивать мышью. */
public final class ClickGui extends Screen {
    private static final int W = 110, ROW = 15;

    private final Screen parent;
    private Hud.Element dragged;
    private int grabX, grabY;

    public ClickGui(Screen parent) {
        super(Component.literal("Lumen"));
        this.parent = parent;
    }

    private static Map<String, List<Module>> columns() {
        Map<String, List<Module>> map = new LinkedHashMap<>();
        for (Module m : Module.values()) map.computeIfAbsent(m.category, k -> new ArrayList<>()).add(m);
        return map;
    }

    private int left() {
        return (width - columns().size() * (W + 6) + 6) / 2;
    }

    private int top() {
        return Math.max(20, height / 2 - 60);
    }

    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float delta) {
        g.fill(0, 0, width, height, 0x70000000);
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float delta) {
        super.render(g, mouseX, mouseY, delta);
        for (Hud.Element e : Hud.Element.values()) {
            if (!e.module.on()) continue;
            int[] p = e.pos();
            g.fill(p[0], p[1], p[0] + e.w, p[1] + e.h, 0x30FFFFFF);
            g.drawString(font, e.module.title, p[0] + 2, p[1] + 2, 0xB0FFFFFF, false);
        }
        int x = left();
        for (Map.Entry<String, List<Module>> column : columns().entrySet()) {
            int y = top();
            g.fill(x, y, x + W, y + ROW + 2, 0xE0101014);
            g.drawString(font, column.getKey(), x + 6, y + 5, Hud.TEXT, false);
            y += ROW + 2;
            for (Module m : column.getValue()) {
                boolean hover = mouseX >= x && mouseX < x + W && mouseY >= y && mouseY < y + ROW;
                g.fill(x, y, x + W, y + ROW, hover ? 0xD0303038 : 0xC0101014);
                if (m.on()) g.fill(x, y, x + 2, y + ROW, Hud.TEXT);
                g.drawString(font, m.title, x + 6, y + 4, m.on() ? Hud.TEXT : 0xFF808088, false);
                y += ROW;
            }
            x += W + 6;
        }
    }

    @Override
    public boolean mouseClicked(MouseButtonEvent event, boolean doubleClick) {
        if (event.button() != 0) return super.mouseClicked(event, doubleClick);
        double mx = event.x(), my = event.y();
        int x = left();
        for (List<Module> column : columns().values()) {
            int y = top() + ROW + 2;
            for (Module m : column) {
                if (mx >= x && mx < x + W && my >= y && my < y + ROW) {
                    m.toggle();
                    return true;
                }
                y += ROW;
            }
            x += W + 6;
        }
        for (Hud.Element e : Hud.Element.values()) {
            int[] p = e.pos();
            if (e.module.on() && mx >= p[0] && mx < p[0] + e.w && my >= p[1] && my < p[1] + e.h) {
                dragged = e;
                grabX = (int) mx - p[0];
                grabY = (int) my - p[1];
                return true;
            }
        }
        return super.mouseClicked(event, doubleClick);
    }

    @Override
    public boolean mouseDragged(MouseButtonEvent event, double dx, double dy) {
        if (dragged == null) return super.mouseDragged(event, dx, dy);
        int nx = Math.max(0, Math.min((int) event.x() - grabX, width - dragged.w));
        int ny = Math.max(0, Math.min((int) event.y() - grabY, height - dragged.h));
        Lumen.config.positions.put(dragged.name(), new int[]{nx, ny});
        return true;
    }

    @Override
    public boolean mouseReleased(MouseButtonEvent event) {
        dragged = null;
        return super.mouseReleased(event);
    }

    @Override
    public void onClose() {
        minecraft.setScreen(parent);
    }

    @Override
    public void removed() {
        Lumen.config.save();
    }

    @Override
    public boolean isPauseScreen() {
        return false;
    }
}
