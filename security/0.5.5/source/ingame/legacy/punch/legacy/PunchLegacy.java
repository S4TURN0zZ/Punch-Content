package punch.legacy;
import java.io.*;
import java.util.Properties;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.gui.GuiScreen;
import net.minecraft.client.gui.ScaledResolution;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.client.event.RenderGameOverlayEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.common.event.FMLInitializationEvent;
import net.minecraftforge.fml.common.eventhandler.SubscribeEvent;
import net.minecraftforge.fml.common.gameevent.TickEvent;
import org.lwjgl.input.Keyboard;
import org.lwjgl.input.Mouse;

@Mod(modid="punchlegacy",name="Punch Client Legacy HUD",version="0.4.0",clientSideOnly=true,acceptedMinecraftVersions="[1.8.9]")
public class PunchLegacy {
    static final int RED=0xffff5365, WHITE=0xfff5f5f5, BG=0xdd15151c;
    static final String[] NAMES={"FPS","Keystrokes","Coordenadas","CPS"};
    static final boolean[] ON={true,true,false,true};
    static final int[] X={8,8,8,8}, Y={8,32,92,116};
    static final int[] W={80,80,145,80}, H={19,52,19,19};
    static final Minecraft MC=Minecraft.func_71410_x();
    static boolean wasShift,wasClick;
    static final java.util.ArrayDeque<Long> clicks=new java.util.ArrayDeque<Long>();
    static File file(){return new File(MC.field_71412_D,"config/punch-legacy.properties");}
    @Mod.EventHandler public void init(FMLInitializationEvent e){
        load();MinecraftForge.EVENT_BUS.register(this);
    }
    static void load(){
        Properties p=new Properties();try(InputStream in=new FileInputStream(file())){p.load(in);
            for(int i=0;i<ON.length;i++){ON[i]=Boolean.parseBoolean(p.getProperty("on"+i,String.valueOf(ON[i])));X[i]=Integer.parseInt(p.getProperty("x"+i,String.valueOf(X[i])));Y[i]=Integer.parseInt(p.getProperty("y"+i,String.valueOf(Y[i])));}
        }catch(Exception ignored){}
    }
    static void save(){
        Properties p=new Properties();for(int i=0;i<ON.length;i++){p.setProperty("on"+i,String.valueOf(ON[i]));p.setProperty("x"+i,String.valueOf(X[i]));p.setProperty("y"+i,String.valueOf(Y[i]));}
        try{file().getParentFile().mkdirs();try(OutputStream out=new FileOutputStream(file())){p.store(out,"Punch HUD");}}catch(Exception ignored){}
    }
    @SubscribeEvent public void tick(TickEvent.ClientTickEvent event){
        if(event.phase!=TickEvent.Phase.END)return;
        if(!Keyboard.isCreated()||!Mouse.isCreated())return;
        boolean shift=Keyboard.isKeyDown(Keyboard.KEY_RSHIFT);
        if(shift&&!wasShift&&MC.field_71462_r==null&&MC.field_71439_g!=null)MC.func_147108_a(new Panel(false));
        wasShift=shift;
    }
    @SubscribeEvent public void mouse(net.minecraftforge.client.event.MouseEvent event){
        if(event.button==0&&event.buttonstate&&MC.field_71462_r==null)clicks.add(System.currentTimeMillis());
    }
    @SubscribeEvent public void overlay(RenderGameOverlayEvent.Post e){
        if(e.type!=RenderGameOverlayEvent.ElementType.ALL||MC.field_71439_g==null||MC.field_71462_r instanceof Panel)return;
        render(false,e.resolution.func_78326_a(),e.resolution.func_78328_b());
    }
    static void box(int x,int y,int w,int h,int color){Gui.func_73734_a(x,y,x+w,y+h,color);}
    static void text(String text,int x,int y,int color){MC.field_71466_p.func_175063_a(text,x,y,color);}
    static void key(String s,int x,int y,int k){boolean d=Keyboard.isKeyDown(k);box(x,y,24,18,d?RED:BG);text(s,x+8,y+5,d?0xff111111:WHITE);}
    static int clamp(int a,int b){return Math.max(0,Math.min(a,Math.max(0,b)));}
    static void render(boolean edit,int width,int height){
        long now=System.currentTimeMillis();while(!clicks.isEmpty()&&now-clicks.peekFirst()>1000)clicks.removeFirst();
        for(int i=0;i<ON.length;i++){
            if(!ON[i]&&!edit)continue;
            int x=clamp(X[i],width-W[i]),y=clamp(Y[i],height-H[i]);
            if(i!=1||edit)box(x,y,W[i],H[i],ON[i]?BG:0x77333333);
            if(i==0)text(Minecraft.func_175610_ah()+" FPS",x+5,y+5,RED);
            if(i==1){key("W",x+28,y,Keyboard.KEY_W);key("A",x+2,y+19,Keyboard.KEY_A);key("S",x+28,y+19,Keyboard.KEY_S);key("D",x+54,y+19,Keyboard.KEY_D);box(x+2,y+39,76,12,Keyboard.isKeyDown(Keyboard.KEY_SPACE)?RED:BG);text("SPACE",x+23,y+41,WHITE);}
            if(i==2&&MC.field_71439_g!=null)text(String.format(java.util.Locale.ROOT,"XYZ %.0f / %.0f / %.0f",MC.field_71439_g.field_70165_t,MC.field_71439_g.field_70163_u,MC.field_71439_g.field_70161_v),x+4,y+5,WHITE);
            if(i==3)text(clicks.size()+" CPS",x+5,y+5,WHITE);
            if(edit){box(x,y,W[i],1,RED);box(x,y+H[i]-1,W[i],1,RED);}
        }
    }
    public static final class Panel extends GuiScreen {
        boolean edit;int drag=-1,dx,dy;
        Panel(boolean edit){this.edit=edit;}
        int left(){return Math.max(0,(field_146294_l-280)/2);}
        int top(){return Math.max(0,(field_146295_m-146)/2);}
        boolean hit(int x,int y,int a,int b,int w,int h){return x>=a&&x<a+w&&y>=b&&y<b+h;}
        void button(String s,int x,int y,int w,boolean active){box(x,y,w,22,active?0xff482632:0xff303038);text(s,x+6,y+7,active?RED:WHITE);}
        @Override public boolean func_73868_f(){return false;}
        @Override public void func_73863_a(int mx,int my,float partial){
            box(0,0,field_146294_l,field_146295_m,edit?0x44000000:0xaa000000);
            if(edit){render(true,field_146294_l,field_146295_m);button("Volver",8,field_146295_m-26,70,true);button("Restablecer",84,field_146295_m-26,90,false);return;}
            int x=left(),y=top();box(x,y,280,146,BG);box(x,y,280,2,RED);
            text("PUNCH CLIENT",x+12,y+10,RED);text("1.8.9  |  HUD",x+12,y+24,WHITE);
            for(int i=0;i<ON.length;i++)button(NAMES[i]+(ON[i]?" ON":" OFF"),x+12+(i%2)*129,y+43+(i/2)*27,124,ON[i]);
            button("Mover HUD",x+12,y+104,124,true);button("Cerrar",x+141,y+104,124,false);
        }
        @Override protected void func_73864_a(int mx,int my,int b){
            if(b!=0)return;
            if(edit){
                if(hit(mx,my,8,field_146295_m-26,70,22)){edit=false;save();return;}
                if(hit(mx,my,84,field_146295_m-26,90,22)){for(int i=0;i<ON.length;i++)X[i]=8;Y[0]=8;Y[1]=32;Y[2]=92;Y[3]=116;save();return;}
                for(int i=ON.length-1;i>=0;i--){int x=clamp(X[i],field_146294_l-W[i]),y=clamp(Y[i],field_146295_m-H[i]);if(hit(mx,my,x,y,W[i],H[i])){drag=i;dx=mx-x;dy=my-y;return;}}
                return;
            }
            int x=left(),y=top();
            for(int i=0;i<ON.length;i++)if(hit(mx,my,x+12+(i%2)*129,y+43+(i/2)*27,124,22)){ON[i]=!ON[i];save();return;}
            if(hit(mx,my,x+12,y+104,124,22)){edit=true;return;}
            if(hit(mx,my,x+141,y+104,124,22))MC.func_147108_a(null);
        }
        @Override protected void func_146273_a(int mx,int my,int b,long t){if(drag>=0){X[drag]=clamp(mx-dx,field_146294_l-W[drag]);Y[drag]=clamp(my-dy,field_146295_m-H[drag]);}}
        @Override protected void func_146286_b(int mx,int my,int b){drag=-1;save();}
        @Override public void func_146281_b(){save();}
    }
}
