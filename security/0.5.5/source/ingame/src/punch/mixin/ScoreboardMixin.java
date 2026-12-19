package punch.mixin;
import punch.Punch;
import net.minecraft.*;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
@Mixin(class_329.class)
public class ScoreboardMixin {
    @Inject(method="method_1757(Lnet/minecraft/class_332;Lnet/minecraft/class_266;)V",at=@At("HEAD"),cancellable=true,remap=false)
    private void punch$before(class_332 draw,class_266 objective,CallbackInfo ci){
        if(!Punch.scoreEnabled()){ci.cancel();return;}
        draw.method_51448().method_22903();
        draw.method_51448().method_22904(Punch.scoreX(),Punch.scoreY(),0);
    }
    @Inject(method="method_1757(Lnet/minecraft/class_332;Lnet/minecraft/class_266;)V",at=@At("RETURN"),remap=false)
    private void punch$after(class_332 draw,class_266 objective,CallbackInfo ci){
        if(Punch.scoreEnabled())draw.method_51448().method_22909();
    }
}
