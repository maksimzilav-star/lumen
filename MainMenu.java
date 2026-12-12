package dev.lumen;

import net.minecraft.client.gui.GuiGraphics;
import net.minecraft.client.gui.components.Button;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.gui.screens.multiplayer.JoinMultiplayerScreen;
import net.minecraft.client.gui.screens.options.OptionsScreen;
import net.minecraft.client.gui.screens.worldselection.SelectWorldScreen;
import net.minecraft.network.chat.Component;

public final class MainMenu extends Screen {
    public MainMenu() {
        super(Component.literal("Lumen"));
    }

    @Override
    protected void init() {
        int y = height / 2 - 30;
        button("Одиночная игра", y, () -> minecraft.setScreen(new SelectWorldScreen(this)));
        button("Сетевая игра", y + 24, () -> minecraft.setScreen(new JoinMultiplayerScreen(this)));
        button("Настройки", y + 48, () -> minecraft.setScreen(new OptionsScreen(this, minecraft.options)));
        button("Lumen", y + 72, () -> minecraft.setScreen(new ClickGui(this)));
        button("Выйти", y + 96, () -> minecraft.stop());
    }

    private void button(String text, int y, Runnable action) {
        addRenderableWidget(Button.builder(Component.literal(text), b -> action.run())
                .bounds(width / 2 - 80, y, 160, 20).build());
    }

    @Override
    public void renderBackground(GuiGraphics g, int mouseX, int mouseY, float delta) {
        g.fillGradient(0, 0, width, height, 0xFF0C0C12, 0xFF22222E);
    }

    @Override
    public void render(GuiGraphics g, int mouseX, int mouseY, float delta) {
        super.render(g, mouseX, mouseY, delta);
        g.drawCenteredString(font, "L U M E N", width / 2, height / 2 - 60, Hud.TEXT);
    }

    @Override
    public boolean shouldCloseOnEsc() {
        return false;
    }
}
