package dev.lumen.mixin;

import dev.lumen.Lumen;
import net.minecraft.client.renderer.GameRenderer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(GameRenderer.class)
public class GameRendererMixin {
    @Inject(method = "getFov", at = @At("RETURN"), cancellable = true)
    private void lumen$zoom(CallbackInfoReturnable<Float> cir) {
        if (Lumen.zooming()) cir.setReturnValue(cir.getReturnValueF() * 0.25f);
    }
}
