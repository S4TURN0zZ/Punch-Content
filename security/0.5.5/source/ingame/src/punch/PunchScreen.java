package punch;
import net.minecraft.*;
import static punch.Punch.*;

/** Original client-side screen; no networking, no hot-loading of JARs. */
public final class PunchScreen extends class_437{
    private boolean edit;private int dragging=-1;private int dx,dy;
    public PunchScreen(boolean edit){super(class_2561.method_43470("PUNCH CLIENT"));this.edit=edit;}
    @Override public boolean method_25421(){return false;}
    private int left(){return Math.max(8,(field_22789-320)/2);}
    private int top(){return Math.max(8,(field_22790-190)/2);}
    private boolean hit(double x,double y,int a,int b,int w,int h){return x>=a&&x<=a+w&&y>=b&&y<=b+h;}
    private void button(class_332 d,String label,int a,int b,int w,int h,boolean on){
        rect(d,a,b,w,h,on?0xff42262e:0xff292a30);text(d,label,a+6,b+(h-8)/2,on?GOLD:WHITE);
    }
    @Override public void method_25394(class_332 d,int mx,int my,float tick){
        rect(d,0,0,field_22789,field_22790,edit?0x55000000:0xa5000000);
        if(edit){drawHud(d,true);button(d,"Volver",8,field_22790-25,65,18,true);button(d,"Restablecer",80,field_22790-25,90,18,false);text(d,"Arrastra los elementos · Esc para salir",8,field_22790-38,WHITE);return;}
        int a=left(),b=top();rect(d,a,b,320,190,PANEL);rect(d,a,b,320,2,GOLD);
        text(d,"PUNCH CLIENT",a+12,b+9,GOLD);text(d,"Módulos y HUD",a+12,b+23,MUTED);button(d,"X",a+294,b+6,19,19,false);
        for(int i=0;i<4;i++)button(d,HUD[i]+(enabled(i)?"  ON":"  OFF"),a+12+(i%2)*78,b+41+(i/2)*22,70,19,enabled(i));
        button(d,"Mover HUD / scoreboard",a+12,b+87,145,20,true);
        text(d,"Cambios de mods: próximo inicio",a+12,b+115,MUTED);
        button(d,"F8: mensaje GG"+(chatShortcut?" ON":" OFF"),a+12,b+132,145,19,chatShortcut);
        button(d,"Cerrar",a+12,b+161,145,19,false);
        for(int i=0;i<MODULES.length;i++){
            int row=i/2,col=i%2;String k=MODULES[i];
            String s=LABELS[i]+(available.contains(k)?"":" *");
            button(d,s,a+166+col*72,b+37+row*26,68,22,selected.contains(k));
        }
        text(d,"* No confirmado",a+166,b+170,MUTED);
    }
    @Override public boolean method_25402(double mx,double my,int button){
        if(button!=0)return false;
        if(edit){
            if(hit(mx,my,8,field_22790-25,65,18)){edit=false;save();return true;}
            if(hit(mx,my,80,field_22790-25,90,18)){x[0]=8;x[1]=8;x[2]=8;x[3]=0;y[0]=8;y[1]=32;y[2]=86;y[3]=0;save();return true;}
            for(int i=3;i>=0;i--){int a=px(i,field_22789),b=py(i,field_22790);if(hit(mx,my,a,b,width(i),height(i))){dragging=i;dx=(int)mx-a;dy=(int)my-b;return true;}}
            return true;
        }
        int a=left(),b=top();
        if(hit(mx,my,a+294,b+6,19,19)||hit(mx,my,a+12,b+161,145,19)){method_25419();return true;}
        if(hit(mx,my,a+12,b+132,145,19)){chatShortcut=!chatShortcut;save();return true;}
        if(hit(mx,my,a+12,b+87,145,20)){edit=true;return true;}
        for(int i=0;i<4;i++)if(hit(mx,my,a+12+(i%2)*78,b+41+(i/2)*22,70,19)){toggle(i);return true;}
        for(int i=0;i<MODULES.length;i++)if(hit(mx,my,a+166+(i%2)*72,b+37+(i/2)*26,68,22)){
            String k=MODULES[i];if(available.contains(k)){if(!selected.remove(k))selected.add(k);request();}return true;}
        return true;
    }
    @Override public boolean method_25403(double mx,double my,int button,double deltaX,double deltaY){
        if(dragging<0)return false;int i=dragging;
        int a=Math.max(0,Math.min(field_22789-width(i),(int)mx-dx));
        int b=Math.max(0,Math.min(field_22790-height(i),(int)my-dy));
        x[i]=i==3?a-(field_22789-width(i)-8):a;
        y[i]=i==3?b-(field_22790/2-25):b;return true;
    }
    @Override public boolean method_25406(double mx,double my,int button){dragging=-1;save();return true;}
    @Override public void method_25419(){save();super.method_25419();}
}
