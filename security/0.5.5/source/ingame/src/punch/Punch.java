package punch;

import com.google.gson.*;
import java.nio.file.*;
import java.util.*;
import net.fabricmc.api.ClientModInitializer;
import net.fabricmc.fabric.api.client.event.lifecycle.v1.ClientTickEvents;
import net.fabricmc.fabric.api.client.rendering.v1.HudRenderCallback;
import net.minecraft.*;
import org.lwjgl.glfw.GLFW;

/** Minecraft 1.21.1, Fabric intermediary namespace. Names documented in README. */
public final class Punch implements ClientModInitializer {
    public static final int GOLD=0xffff5365, WHITE=0xfff5f5f5, MUTED=0xffa8a8b0, PANEL=0xe918191e;
    private static final Gson GSON=new GsonBuilder().setPrettyPrinting().create();
    static final String[] HUD={"FPS","Teclas","Coordenadas","Scoreboard"};
    static final String[] MODULES={"performance","shaders","hud","zoom","cosmetics","fps_extra","emotes","menu","entity_culling","dynamic_fps"};
    static final String[] LABELS={"Sodium","Iris","BetterF3","Zoom","Skin 3D","FPS extra","Emotes","Mod Menu","Culling","Dyn. FPS"};
    static boolean fps=true,keys=true,coords=false,score=true;
    static int[] x={8,8,8,0}, y={8,32,86,0};
    static final Set<String> selected=new LinkedHashSet<>();
    static final Set<String> available=new HashSet<>(Arrays.asList(MODULES));
    private static boolean pressed=false, chatPressed=false;
    static boolean chatShortcut=false;
    static Path folder(){return class_310.method_1551().field_1697.toPath().resolve("config");}
    static void load(){
        try{
            JsonObject o=JsonParser.parseString(Files.readString(folder().resolve("punch-hud.json"))).getAsJsonObject();
            fps=o.get("fps").getAsBoolean();keys=o.get("keys").getAsBoolean();coords=o.get("coords").getAsBoolean();score=o.get("score").getAsBoolean();
            chatShortcut=o.has("chatShortcut")&&o.get("chatShortcut").getAsBoolean();
            for(int i=0;i<4;i++){x[i]=o.getAsJsonArray("x").get(i).getAsInt();y[i]=o.getAsJsonArray("y").get(i).getAsInt();}
        }catch(Exception ignored){}
        try{
            JsonObject o=JsonParser.parseString(Files.readString(folder().resolve("punch-modules.json"))).getAsJsonObject();
            selected.clear();for(JsonElement m:o.getAsJsonArray("modules"))selected.add(m.getAsString());
            if(o.has("available")){available.clear();for(JsonElement m:o.getAsJsonArray("available"))available.add(m.getAsString());}
        }catch(Exception ignored){}
    }
    static boolean enabled(int i){return switch(i){case 0->fps;case 1->keys;case 2->coords;default->score;};}
    static void toggle(int i){switch(i){case 0->fps=!fps;case 1->keys=!keys;case 2->coords=!coords;case 3->score=!score;}save();}
    static void write(String name,Object data){
        try{Files.createDirectories(folder());Path f=folder().resolve(name);Path tmp=f.resolveSibling(name+".tmp");Files.writeString(tmp,GSON.toJson(data));Files.move(tmp,f,StandardCopyOption.REPLACE_EXISTING);}catch(Exception ignored){}
    }
    static void save(){write("punch-hud.json",Map.of("fps",fps,"keys",keys,"coords",coords,"score",score,"x",x,"y",y,"chatShortcut",chatShortcut));}
    static void request(){write("punch-module-request.json",Map.of("modules",selected));}
    @Override public void onInitializeClient(){
        load();
        ClientTickEvents.END_CLIENT_TICK.register(client->{
            boolean down=GLFW.glfwGetKey(client.method_22683().method_4490(),GLFW.GLFW_KEY_RIGHT_SHIFT)==GLFW.GLFW_PRESS;
            if(down&&!pressed&&client.field_1724!=null&&client.field_1755==null)client.method_1507(new PunchScreen(false));
            pressed=down;
            boolean chat=GLFW.glfwGetKey(client.method_22683().method_4490(),GLFW.GLFW_KEY_F8)==GLFW.GLFW_PRESS;
            if(chatShortcut&&chat&&!chatPressed&&client.field_1724!=null&&client.field_1755==null)client.method_1507(new class_408("GG"));
            chatPressed=chat;
        });
        HudRenderCallback.EVENT.register((draw,tick)->{
            class_310 c=class_310.method_1551();
            if(c.field_1724!=null&&!c.field_1690.field_1842&&!(c.field_1755 instanceof PunchScreen))
                drawHud(draw,false);
        });
    }
    static void text(class_332 d,String s,int x,int y,int c){d.method_25303(class_310.method_1551().field_1772,s,x,y,c);}
    static void rect(class_332 d,int x,int y,int w,int h,int c){d.method_25294(x,y,x+w,y+h,c);}
    static int width(int i){return switch(i){case 0->75;case 1->80;case 2->150;default->105;};}
    static int height(int i){return switch(i){case 0->18;case 1->50;case 2->18;default->55;};}
    static int px(int i,int w){return i==3?w-width(i)-8+x[i]:x[i];}
    static int py(int i,int h){return i==3?h/2-25+y[i]:y[i];}
    static void drawHud(class_332 d,boolean edit){
        class_310 c=class_310.method_1551();int sw=c.method_22683().method_4486(),sh=c.method_22683().method_4502();
        for(int i=0;i<4;i++){
            if(!edit&&(!enabled(i)||i==3))continue;
            int a=px(i,sw),b=py(i,sh),w=width(i),h=height(i);
            if(edit||i!=1)rect(d,a,b,w,h,enabled(i)?0xbb101014:0x55353535);
            if(i==0)text(d,c.method_47599()+" FPS",a+5,b+5,GOLD);
            if(i==1){
                class_315 o=c.field_1690;
                key(d,"W",a+28,b,o.field_1894.method_1434());
                key(d,"A",a+2,b+19,o.field_1913.method_1434());
                key(d,"S",a+28,b+19,o.field_1881.method_1434());
                key(d,"D",a+54,b+19,o.field_1849.method_1434());
                rect(d,a+2,b+38,76,10,o.field_1903.method_1434()?GOLD:0xcc141418);
                text(d,"SPACE",a+24,b+39,o.field_1903.method_1434()?0xff161616:WHITE);
            }
            if(i==2&&c.field_1724!=null)text(d,String.format(Locale.ROOT,"XYZ %.0f / %.0f / %.0f",c.field_1724.method_23317(),c.field_1724.method_23318(),c.field_1724.method_23321()),a+4,b+5,WHITE);
            if(i==3)text(d,"Scoreboard",a+5,b+5,GOLD);
            if(edit){rect(d,a,b,w,1,GOLD);rect(d,a,b+h-1,w,1,GOLD);}
        }
    }
    private static void key(class_332 d,String s,int x,int y,boolean down){rect(d,x,y,24,17,down?GOLD:0xcc141418);text(d,s,x+8,y+5,down?0xff161616:WHITE);}
    public static int scoreX(){return x[3];} public static int scoreY(){return y[3];}public static boolean scoreEnabled(){return score;}
}
