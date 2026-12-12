package dev.lumen;

import com.mojang.blaze3d.platform.InputConstants;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.keybinding.v1.KeyBindingHelper;
import net.fabricmc.fabric.api.client.rendering.v1.hud.HudElementRegistry;
import net.fabricmc.fabric.api.client.rendering.v1.hud.VanillaHudElements;
import net.fabricmc.fabric.api.event.player.AttackEntityCallback;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.TitleScreen;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.resources.Identifier;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import org.lwjgl.glfw.GLFW;

public final class Lumen implements ClientModInitializer {
    public static Config config;
    public static long lastHit;

    private static KeyMapping menuKey;
    private static KeyMapping zoomKey;
    private boolean gaveNightVision;
    private int ticks;

    public static boolean zooming() {
        return zoomKey != null && zoomKey.isDown() && Module.ZOOM.on();
    }

    @Override
    public void onInitializeClient() {
        config = Config.load();

        KeyMapping.Category category = KeyMapping.Category.register(Identifier.fromNamespaceAndPath("lumen", "main"));
        menuKey = KeyBindingHelper.registerKeyBinding(new KeyMapping(
                "key.lumen.menu", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_RIGHT_SHIFT, category));
        zoomKey = KeyBindingHelper.registerKeyBinding(new KeyMapping(
                "key.lumen.zoom", InputConstants.Type.KEYSYM, GLFW.GLFW_KEY_C, category));

        HudElementRegistry.addLast(Identifier.fromNamespaceAndPath("lumen", "hud"),
                (graphics, delta) -> Hud.render(graphics));
        HudElementRegistry.replaceElement(VanillaHudElements.CROSSHAIR, vanilla -> (graphics, delta) -> {
            if (Module.CROSSHAIR.on()) Hud.crosshair(graphics);
            else vanilla.render(graphics, delta);
        });

        AttackEntityCallback.EVENT.register((player, level, hand, entity, hit) -> {
            if (level.isClientSide() && !player.isSpectator()) {
                lastHit = System.currentTimeMillis();
                if (Module.HIT_PARTICLES.on()) {
                    Minecraft.getInstance().particleEngine.createTrackingEmitter(entity, ParticleTypes.ENCHANTED_HIT);
                }
            }
            return InteractionResult.PASS;
        });

        ClientTickEvents.END_CLIENT_TICK.register(this::tick);
    }

    private void tick(Minecraft mc) {
        ticks++;
        while (menuKey.consumeClick()) {
            if (mc.screen == null) mc.setScreen(new ClickGui(null));
        }
        if (Module.MENU.on() && mc.screen != null && mc.screen.getClass() == TitleScreen.class) {
            mc.setScreen(new MainMenu());
        }

        LocalPlayer player = mc.player;
        if (player == null || mc.level == null) {
            gaveNightVision = false;
            return;
        }

        // Только клиентский эффект; настоящий эффект от сервера не трогаем.
        if (Module.FULLBRIGHT.on()) {
            if (!player.hasEffect(MobEffects.NIGHT_VISION)) {
                player.addEffect(new MobEffectInstance(MobEffects.NIGHT_VISION, MobEffectInstance.INFINITE_DURATION, 0, false, false, false));
                gaveNightVision = true;
            }
        } else if (gaveNightVision) {
            player.removeEffect(MobEffects.NIGHT_VISION);
            gaveNightVision = false;
        }

        if (Module.AUTOSPRINT.on() && mc.screen == null && mc.options.keyUp.isDown()
                && !player.isShiftKeyDown() && !player.isUsingItem() && !player.horizontalCollision
                && player.getFoodData().getFoodLevel() > 6) {
            player.setSprinting(true);
        }

        double dx = player.getX() - player.xo;
        double dz = player.getZ() - player.zo;
        if (Module.TRAIL.on() && dx * dx + dz * dz > 0.005) {
            mc.level.addParticle(ParticleTypes.END_ROD, player.getX(), player.getY() + 0.15, player.getZ(), 0, 0, 0);
        }
        // Нимб виден от третьего лица.
        if (Module.HALO.on() && !mc.options.getCameraType().isFirstPerson() && ticks % 2 == 0) {
            for (int i = 0; i < 8; i++) {
                double a = Math.PI * 2 * i / 8 + ticks * 0.05;
                mc.level.addParticle(ParticleTypes.WAX_OFF, player.getX() + Math.cos(a) * 0.4,
                        player.getY() + player.getBbHeight() + 0.25, player.getZ() + Math.sin(a) * 0.4, 0, 0, 0);
            }
        }
    }
}
