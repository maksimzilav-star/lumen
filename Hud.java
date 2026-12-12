package dev.lumen;

import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Font;
import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;

import java.util.ArrayList;
import java.util.List;

public final class Hud {
    static final int BG = 0x80101014;
    static final int TEXT = 0xFFFFFFFF;

    /** Перетаскиваемые элементы: позиция по умолчанию и размер рамки. */
    enum Element {
        FPS(Module.FPS, 4, 4, 60, 13),
        PING(Module.PING, 4, 19, 60, 13),
        COORDS(Module.COORDS, 4, 34, 150, 13),
        ARMOR(Module.ARMOR, 4, 52, 46, 72),
        EFFECTS(Module.EFFECTS, 4, 130, 120, 39),
        KEYS(Module.KEYS, 200, 4, 62, 62);

        final Module module;
        final int defX, defY, w, h;

        Element(Module module, int x, int y, int w, int h) {
            this.module = module;
            this.defX = x;
            this.defY = y;
            this.w = w;
            this.h = h;
        }

        int[] pos() {
            int[] p = Lumen.config.positions.get(name());
            return p != null && p.length == 2 ? p : new int[]{defX, defY};
        }
    }

    static void render(GuiGraphics g) {
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer player = mc.player;
        if (player == null || mc.options.hideGui) return;

        for (Element e : Element.values()) {
            if (!e.module.on()) continue;
            int[] p = e.pos();
            int x = Math.max(0, Math.min(p[0], g.guiWidth() - e.w));
            int y = Math.max(0, Math.min(p[1], g.guiHeight() - e.h));
            switch (e) {
                case FPS -> label(g, mc.font, mc.getFps() + " FPS", x, y);
                case PING -> {
                    PlayerInfo info = player.connection.getPlayerInfo(player.getUUID());
                    label(g, mc.font, (info == null ? 0 : info.getLatency()) + " мс", x, y);
                }
                case COORDS -> label(g, mc.font, String.format("XYZ %d %d %d · %s",
                        player.getBlockX(), player.getBlockY(), player.getBlockZ(), player.getDirection().getName()), x, y);
                case ARMOR -> armor(g, mc.font, player, x, y);
                case EFFECTS -> effects(g, mc.font, player, x, y);
                case KEYS -> keys(g, mc, x, y);
            }
        }

        long age = System.currentTimeMillis() - Lumen.lastHit;
        if (Module.HITMARKER.on() && age < 250) {
            int cx = g.guiWidth() / 2, cy = g.guiHeight() / 2;
            for (int i = 4; i < 8; i++) {
                g.fill(cx - i, cy - i, cx - i + 1, cy - i + 1, TEXT);
                g.fill(cx + i, cy - i, cx + i + 1, cy - i + 1, TEXT);
                g.fill(cx - i, cy + i, cx - i + 1, cy + i + 1, TEXT);
                g.fill(cx + i, cy + i, cx + i + 1, cy + i + 1, TEXT);
            }
        }
    }

    static void crosshair(GuiGraphics g) {
        if (!Minecraft.getInstance().options.getCameraType().isFirstPerson()) return;
        int cx = g.guiWidth() / 2, cy = g.guiHeight() / 2;
        g.fill(cx - 5, cy, cx - 2, cy + 1, TEXT);
        g.fill(cx + 3, cy, cx + 6, cy + 1, TEXT);
        g.fill(cx, cy - 5, cx + 1, cy - 2, TEXT);
        g.fill(cx, cy + 3, cx + 1, cy + 6, TEXT);
    }

    private static void label(GuiGraphics g, Font font, String text, int x, int y) {
        g.fill(x, y, x + font.width(text) + 8, y + 13, BG);
        g.drawString(font, text, x + 4, y + 3, TEXT, false);
    }

    private static void armor(GuiGraphics g, Font font, LocalPlayer player, int x, int y) {
        EquipmentSlot[] slots = {EquipmentSlot.HEAD, EquipmentSlot.CHEST, EquipmentSlot.LEGS, EquipmentSlot.FEET};
        for (int i = 0; i < slots.length; i++) {
            ItemStack stack = player.getItemBySlot(slots[i]);
            if (stack.isEmpty()) continue;
            int row = y + i * 18;
            g.renderItem(stack, x, row);
            if (stack.isDamageableItem()) {
                int percent = 100 * (stack.getMaxDamage() - stack.getDamageValue()) / stack.getMaxDamage();
                g.drawString(font, percent + "%", x + 20, row + 4, TEXT, true);
            }
        }
    }

    private static void effects(GuiGraphics g, Font font, LocalPlayer player, int x, int y) {
        List<String> lines = new ArrayList<>();
        for (MobEffectInstance effect : player.getActiveEffects()) {
            if (!effect.isVisible()) continue;
            int seconds = effect.getDuration() / 20;
            String time = effect.isInfiniteDuration() ? "∞" : String.format("%d:%02d", seconds / 60, seconds % 60);
            lines.add(effect.getEffect().value().getDisplayName().getString()
                    + " " + (effect.getAmplifier() + 1) + " · " + time);
        }
        for (int i = 0; i < lines.size(); i++) label(g, font, lines.get(i), x, y + i * 13);
    }

    private static void keys(GuiGraphics g, Minecraft mc, int x, int y) {
        key(g, mc.font, mc.options.keyUp, "W", x + 21, y, 20);
        key(g, mc.font, mc.options.keyLeft, "A", x, y + 21, 20);
        key(g, mc.font, mc.options.keyDown, "S", x + 21, y + 21, 20);
        key(g, mc.font, mc.options.keyRight, "D", x + 42, y + 21, 20);
        key(g, mc.font, mc.options.keyAttack, "ЛКМ", x, y + 42, 30);
        key(g, mc.font, mc.options.keyUse, "ПКМ", x + 32, y + 42, 30);
    }

    private static void key(GuiGraphics g, Font font, KeyMapping key, String name, int x, int y, int w) {
        boolean down = key.isDown();
        g.fill(x, y, x + w, y + 20, down ? 0xD0FFFFFF : BG);
        g.drawString(font, name, x + (w - font.width(name)) / 2, y + 6, down ? 0xFF101014 : TEXT, false);
    }
}
