#include "imgui.h"
#include "imgui_internal.h"
#include <vector>
#include <string>
#include <string_view>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdint>
#include <algorithm>
#include <map>
#include <cfloat>
struct Img{int w,h;std::vector<uint8_t>p;};
struct ID3D11ShaderResourceView{std::vector<Img> mip;};
static ID3D11ShaderResourceView* Load(const std::string&n){static std::map<std::string,ID3D11ShaderResourceView*>c;if(c.count(n))return c[n];std::string cmd="python3 /home/claude/bo3-zombies-skyrim/tools/uitest/raw.py '"+n+"'";FILE*f=popen(cmd.c_str(),"r");int d[2];if(fread(d,4,2,f)!=2){pclose(f);printf("missing %s\n",n.c_str());return c[n]=nullptr;}auto*t=new ID3D11ShaderResourceView;Img i{d[0],d[1],{}};i.p.resize(size_t(d[0])*d[1]*4);size_t r=fread(i.p.data(),1,i.p.size(),f);(void)r;pclose(f);t->mip.push_back(i);while(t->mip.back().w>4&&t->mip.back().h>4){auto&a=t->mip.back();Img b{a.w/2,a.h/2,{}};b.p.resize(size_t(b.w)*b.h*4);for(int y=0;y<b.h;y++)for(int x=0;x<b.w;x++)for(int k=0;k<4;k++){int s=0;for(int q=0;q<4;q++)s+=a.p[(size_t(y*2+q/2)*a.w+x*2+q%2)*4+k];b.p[(size_t(y)*b.w+x)*4+k]=s/4;}t->mip.push_back(b);}return c[n]=t;}
int g_device=1,g_context=1;
namespace DirectX{int CreateWICTextureFromFile(int,int,const wchar_t*w,void*,ID3D11ShaderResourceView**o){std::wstring s(w);std::string n(s.begin(),s.end());*o=Load(n.substr(n.rfind('\\')+1));return 0;}}
struct Log{template<class...A>void info(A...){}};namespace logger{template<class...A>void info(A&&...){}}
#include <format>
namespace fmt{template<class...A>std::string format(std::format_string<A...>f,A&&...a){return std::format(f,std::forward<A>(a)...);}}
namespace RE{struct TESShout{};struct PlayerCharacter{static PlayerCharacter*GetSingleton(){static PlayerCharacter p;return&p;}bool HasShout(TESShout*){return true;}};struct TESDataHandler{static TESDataHandler*GetSingleton(){static TESDataHandler d;return&d;}template<class T>T*LookupForm(int,int){static T t;return&t;}};}
namespace gen{constexpr int kPlugin=0,kUpdraftShout=0,kDanceShout=1,kMaxPerks=5;struct Pk{std::string_view id,label;int cost;};
#include "gen.inc"
struct Sho{std::string_view label;};constexpr std::array<Sho,1>kShouts{{{"Tiny Terrors"}}};}
namespace Hud{
struct KitLine{int id;std::string name,info;int tier,asc,cost;bool can,carried;std::uint32_t color;};
struct Wh{int id;std::string title,info,text;int group;};
struct State{int altarFocus=0,altarOpen=210,points=24650,perkSel=6,perkSlots=5,dragonBond=2,shrineShout=-1,trialDone=1,trialActive=0,trialNext=1,whisperGroup=0;bool altarFreed=false,trialsOn=true,bondLocked=false;std::string trialCity="Whiterun",trialLock,trialBoss="Krosis",trialBossLine;std::vector<KitLine>kitLines,armoryLines;std::vector<Wh>whispers;std::array<int,20>perkStacks{};std::array<int,5>trialKind{0,1,4,-1,-1};std::array<std::string,5>trialTitle,trialDesc;};}
int g_cls=0;
namespace Classes{int Get(){return g_cls;}std::string_view Name(int c){constexpr const char*n[]={"Necromancer","Battle-mage","Alchemist","Doomcaller"};return n[c];}int SwitchCost(){return 10000;}}
namespace Perks{std::vector<int>Menu(){return gen::Menu(g_cls);}}
namespace Movement{constexpr int kBondCost[]={3000,6000,9000};}
namespace Party{int FriendCount(){return 0;}}
namespace Eggs{std::string GroupName(int g){const char*n[]={"The Altar","The Ossuary","The Spear's Ghost","The Wand","The Forging"};return n[g];}}
ID3D11ShaderResourceView*g_essence,*g_itemEmblems,*g_altarIcons,*g_m2Panel,*g_trialCards[12],*g_whisperCards[6];std::array<ID3D11ShaderResourceView*,20>g_perkIcons{};
bool g_padLast=false;ImFont*g_title,*g_body,*g_num;
ImU32 Fade(ImU32 c,float a){return(c&0x00FFFFFF)|(static_cast<ImU32>(((c>>24)&0xFF)*std::clamp(a,0.f,1.f))<<24);}
float EaseOut(float t){t=std::clamp(t,0.f,1.f);return 1-(1-t)*(1-t)*(1-t);}
ImVec2 Measure(ImFont*f,float px,const std::string&s){return f->CalcTextSizeA(px,FLT_MAX,0,s.c_str());}
std::string Upper(std::string s){for(auto&c:s)c=char(toupper((unsigned char)c));return s;}
std::string Num(int v){std::string s=std::to_string(v);for(int i=int(s.size())-3;i>0;i-=3)s.insert(i,",");return s;}
void PadGlyph(ImDrawList*dl,ImVec2 c,float r,std::string_view n,float a){dl->AddCircle(c,r,IM_COL32(255,255,255,int(255*a)));}
void AddOn(const ImDrawList*,const ImDrawCmd*){}
#include "tally.inc"
ID3D11ShaderResourceView*ClassPainting(int c){const char*n[]={"class_necromancer.jpg","class_battlemage.jpg","class_alchemist.jpg","class_doomcaller.jpg"};return Load(n[c]);}
#include "../../src/HudAltar.inl"
#include "../../src/Codex.h"
#include <sstream>
#include <unordered_map>
#include <unordered_set>
#include <atomic>
#include <cstring>
namespace codex=coa::codex;
#define FAILED(x) ((x)!=0)
#define SUCCEEDED(x) ((x)==0)
struct ID3D11Resource{void Release(){}};
int g_sel=0,g_step=0;ImVec2 g_cursor{-1,-1};
namespace DirectX{int CreateWICTextureFromFile(int a,int b,const wchar_t*w,std::nullptr_t,ID3D11ShaderResourceView**o){return CreateWICTextureFromFile(a,b,w,(void*)nullptr,o);}int CreateWICTextureFromFile(int a,int b,const wchar_t*w,ID3D11Resource**,ID3D11ShaderResourceView**o){return CreateWICTextureFromFile(a,b,w,(void*)nullptr,o);}}
namespace gen{enum class Sound{sx_ui_page};const std::array<int,10>kTowns{};}
namespace Audio{void Ui(gen::Sound,float){}}
namespace Hud{std::string PadWord(const char*s){return s;}}
namespace Gun{constexpr int kDebuffKinds=14;}
namespace RE{struct BookMenu{static constexpr int MENU_NAME=0;};enum class UI_MESSAGE_TYPE{kHide};struct UIMessageQueue{static UIMessageQueue*GetSingleton(){return nullptr;}void AddMessage(int,UI_MESSAGE_TYPE,void*){}};}
namespace Classes{struct CodexKit{std::string name,info;int tier{0},asc{0},cost{-1};bool can{false},carried{true};std::uint32_t color{0};};struct CodexSnap{int cls{-1},nights{0},freed{0},points{0};std::string wonder;std::vector<CodexKit>kit;};
CodexSnap Codex(){return{g_cls,14,4,24650,"Bonelord's Greatblade",{{"Necromancer's Scythe","Tier II  ->  Soul-fed Blade: ten souls and it ignites for 8 s",2,0,6000,true,true},{"Necromancer Set","Tier II  ->  20% less damage, 4 summons at once",2,0,6000,true,true},{"Spectral Wolves","Legendary: two wolves for 60 seconds",3,0,-1,false,true},{"Draugr","Tier I  ->  A stronger draugr",1,0,3000,true,true}}};}
std::vector<std::string>Progress(int&){return{"<b>Raise the Fallen</b> - 1 in 10 of the dead you kill rises to fight for you for 15 s.","<b>Next summon:</b> the Ghost Warrior, when a 4th city is free."};}
int Selected(){return g_sel;}void Hover(int){}bool Switching(){return false;}}
namespace Intro{int SetupStep(){return g_step;}int SetupSel(){return g_sel;}void SetupHover(int,bool){}}
ImVec2 Cursor(ImVec2){return g_cursor;}void DrawPingCursor(ImDrawList*,ImVec2,float,float,bool=false){}
void Panel(ImDrawList*,ImVec2,ImVec2,float,float=1){}
constexpr ImU32 kGold=IM_COL32(196,170,112,255),kParch=IM_COL32(232,226,214,255),kRune=IM_COL32(150,134,98,255);
std::atomic<int>g_cxScroll{0},g_cxChapter{0},g_cxBook{0};ID3D11ShaderResourceView*g_debuffIcons;
#include "pages.inc"
int W=2560,H=1440;std::vector<float>fb;
void Tri(const ImDrawVert&a,const ImDrawVert&b,const ImDrawVert&c,ImVec4 cl,const Img*im,ID3D11ShaderResourceView*sv,bool add){
 float ar=(b.pos.x-a.pos.x)*(c.pos.y-a.pos.y)-(b.pos.y-a.pos.y)*(c.pos.x-a.pos.x);if(fabsf(ar)<1e-6)return;
 int x0=std::max(int(floorf(std::min({a.pos.x,b.pos.x,c.pos.x}))),int(cl.x)),x1=std::min(int(ceilf(std::max({a.pos.x,b.pos.x,c.pos.x}))),int(cl.z)),y0=std::max(int(floorf(std::min({a.pos.y,b.pos.y,c.pos.y}))),int(cl.y)),y1=std::min(int(ceilf(std::max({a.pos.y,b.pos.y,c.pos.y}))),int(cl.w));x0=std::max(x0,0);y0=std::max(y0,0);x1=std::min(x1,W);y1=std::min(y1,H);
 if(sv){float ua=fabsf((b.uv.x-a.uv.x)*(c.uv.y-a.uv.y)-(b.uv.y-a.uv.y)*(c.uv.x-a.uv.x))*sv->mip[0].w*sv->mip[0].h/fabsf(ar);int l=std::clamp(int(roundf(0.5f*log2f(std::max(ua,1.f)))),0,int(sv->mip.size())-1);im=&sv->mip[l];}
 auto col=[](ImU32 v,int k){return float((v>>(8*k))&255)/255;};
 auto edge=[](ImVec2 p,ImVec2 q){return(q.y==p.y&&q.x>p.x)||(q.y<p.y);};bool pos=ar>0;
 for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){float px=x+.5f,py=y+.5f;float w0=((b.pos.x-px)*(c.pos.y-py)-(b.pos.y-py)*(c.pos.x-px))/ar,w1=((c.pos.x-px)*(a.pos.y-py)-(c.pos.y-py)*(a.pos.x-px))/ar,w2=1-w0-w1;
  auto ok=[&](float w,ImVec2 p,ImVec2 q){return w>1e-7f||(fabsf(w)<=1e-7f&&(pos?edge(p,q):edge(q,p)));};if(!ok(w0,b.pos,c.pos)||!ok(w1,c.pos,a.pos)||!ok(w2,a.pos,b.pos))continue;
  float t[4]={1,1,1,1};if(im){float u=(a.uv.x*w0+b.uv.x*w1+c.uv.x*w2)*im->w-.5f,v=(a.uv.y*w0+b.uv.y*w1+c.uv.y*w2)*im->h-.5f;int ix=int(floorf(u)),iy=int(floorf(v));float fx=u-ix,fy=v-iy;auto g=[&](int X,int Y,int k){X=std::clamp(X,0,im->w-1);Y=std::clamp(Y,0,im->h-1);return im->p[(size_t(Y)*im->w+X)*4+k]/255.f;};for(int k=0;k<4;k++)t[k]=(g(ix,iy,k)*(1-fx)+g(ix+1,iy,k)*fx)*(1-fy)+(g(ix,iy+1,k)*(1-fx)+g(ix+1,iy+1,k)*fx)*fy;}
  float A=t[3]*(col(a.col,3)*w0+col(b.col,3)*w1+col(c.col,3)*w2);float*d=&fb[(size_t(y)*W+x)*3];for(int k=0;k<3;k++){float s=t[k]*(col(a.col,k)*w0+col(b.col,k)*w1+col(c.col,k)*w2);d[k]=add?std::min(1.f,d[k]+s*A):d[k]*(1-A)+s*A;}}}
int main(int c,char**v){
 ImGui::CreateContext();auto&io=ImGui::GetIO();if(c>3){W=atoi(v[2]);H=atoi(v[3]);}io.DisplaySize={float(W),float(H)};io.DeltaTime=1/60.f;io.IniFilename=nullptr;io.BackendFlags|=ImGuiBackendFlags_RendererHasTextures;std::string F="/home/claude/bo3-zombies-skyrim/assets/fonts/";g_body=io.Fonts->AddFontFromFileTTF((F+"Philosopher-Regular.ttf").c_str(),20);g_num=g_title=io.Fonts->AddFontFromFileTTF((F+"Philosopher-Bold.ttf").c_str(),20);g_hf=g_inter=g_body;g_hfb=g_num;g_cinzel=io.Fonts->AddFontFromFileTTF((F+"Cinzel-Medium.ttf").c_str(),20);g_cinzelB=io.Fonts->AddFontFromFileTTF((F+"Cinzel-Bold.ttf").c_str(),20);
 g_essence=Load("essence.png");g_itemEmblems=Load("itememblems.png");g_altarIcons=Load("altaricons.png");
 for(int i=0;i<20;i++)g_perkIcons[i]=Load("perks/"+std::string(gen::kPerks[i].id)+".png");const char*tk[]={"hold","rot","defend","stones","totems","bloodmoon","ravens","wraiths","marked","challenge","carry","shards"};for(int i=0;i<12;i++)g_trialCards[i]=Load(std::string("trial_")+tk[i]+".jpg");const char*wk[]={"altar","ossuary","spear","wand","forging","main"};for(int i=0;i<6;i++)g_whisperCards[i]=Load(std::string("whisper_")+wk[i]+".jpg");
 Hud::State s;std::string pg=v[1];
 s.kitLines={{40,"Necromancer's Scythe","Tier II: Death Mark and Soul Rip. Next: Soul-fed Blade.",2,0,6000,true,true,0},{41,"Necromancer Set","15% less damage, 3 summons at once. Next: 20%, 4 summons.",2,0,6000,true,true,0},{42,"Spectral Wolves","Tier III: two wolves for 60 seconds.",3,0,-1,false,true,0}};
 s.armoryLines={{100,"Draugr","A draugr rises to fight for 60 seconds.",1,0,3000,true,true,0},{101,"Ghost Warrior","Free 4 cities to unlock.",0,0,-1,false,true,0},{102,"Wrathman","Free 6 cities to unlock.",0,0,-1,false,true,0},{103,"Bonelord","Free 8 cities to unlock.",0,0,-1,false,true,0},{104,"Dragon Priest","Free 9 cities to unlock.",0,0,-1,false,true,0}};
 s.trialTitle={"Hold the Light","Purge the Rot","Shoot the Totems"};s.trialDesc={"Slay 25 of the risen inside the ring of runes round the altar","Destroy the 4 rot-seals spreading the dead through the city","Find and strike the 6 dragon-skull totems hidden on roofs and walls"};s.trialBossLine="Comes when the three trials are won (1 of 3)";
 s.whispers={{7,"The Altar stirs","","Something older than the dragons sleeps under this stone. It hears the dead walk at night, and it remembers their names.",0},{8,"The stones answer","","Strike the heart stone, and the six will sing. Answer them in the order they sang.",0},{20,"Bones","","The dead you marked left something behind.",1}};
 for(int q:{0,8,3})s.perkStacks[gen::Menu(0)[q%gen::Menu(0).size()]]=1;
 if(pg=="kit")s.altarOpen=210,s.altarFocus=40;if(pg=="armory")s.altarOpen=211,s.altarFocus=100;if(pg=="perks")s.altarOpen=212,s.altarFocus=3,s.perkSel=6;if(pg=="freed")s.altarOpen=212,s.altarFocus=3,s.perkSel=1,s.altarFreed=true,s.trialsOn=false,s.trialCity="Riverwood";if(pg=="thuum")s.altarOpen=213,s.altarFocus=20;if(pg=="trials")s.altarOpen=214,s.altarFocus=11;if(pg=="whispers")s.altarOpen=215,s.altarFocus=400;if(pg=="alch"){g_cls=2;s.altarOpen=212;s.altarFocus=3;s.perkSel=5;}if(pg=="mage"){g_cls=1;s.altarOpen=212;s.altarFocus=3;s.perkSel=7;}if(pg=="doom"){g_cls=3;s.altarOpen=212;s.altarFocus=3;s.perkSel=4;}
 for(int f=0;f<70;f++){ImGui::NewFrame();auto*dl=ImGui::GetBackgroundDrawList();if(pg.rfind("pick",0)==0)g_sel=pg[4]-48,DrawClassPicker(dl,io.DisplaySize,H/1080.f,10+f/60.f);else if(pg.rfind("setup",0)==0)g_step=pg[5]-48,g_sel=pg[6]-48,DrawSetup(dl,io.DisplaySize,H/1080.f,10+f/60.f);else if(pg.rfind("book",0)==0){if(!f){g_debuffIcons=Load("debuffs.png");g_cxOpenBook=pg[4]-48;g_cxCh=-1;}if(f==1)g_cxChapter=atoi(pg.c_str()+6);DrawCodex(io.DisplaySize,10+f/60.f,0);}else StoneAltar(dl,s,io.DisplaySize,10+f/60.f);ImGui::Render();auto*dd=ImGui::GetDrawData();if(dd->Textures)for(auto*t:*dd->Textures)if(t->Status!=ImTextureStatus_OK&&t->Status!=ImTextureStatus_Destroyed){if(t->Status==ImTextureStatus_WantDestroy){t->SetTexID(ImTextureID_Invalid);t->SetStatus(ImTextureStatus_Destroyed);}else{t->SetTexID(ImTextureID(1));t->SetStatus(ImTextureStatus_OK);}}}
 fb.resize(size_t(W)*H*3);auto*bg=Load("@bg");for(int y=0;y<H;y++)for(int x=0;x<W;x++)for(int k=0;k<3;k++)fb[(size_t(y)*W+x)*3+k]=bg?bg->mip[0].p[(size_t(y*bg->mip[0].h/H)*bg->mip[0].w+x*bg->mip[0].w/W)*4+k]/255.f*.8f:.15f;
 auto*dd=ImGui::GetDrawData();auto*ft=io.Fonts->TexData;Img fi{ft->Width,ft->Height,{}};fi.p.resize(size_t(ft->Width)*ft->Height*4);for(size_t i=0;i<size_t(ft->Width)*ft->Height;i++){if(ft->BytesPerPixel==4)memcpy(&fi.p[i*4],(uint8_t*)ft->Pixels+i*4,4);else{fi.p[i*4]=fi.p[i*4+1]=fi.p[i*4+2]=255;fi.p[i*4+3]=((uint8_t*)ft->Pixels)[i];}}
 for(auto*l:dd->CmdLists){bool add=false;for(auto&cmd:l->CmdBuffer){if(cmd.UserCallback){add=cmd.UserCallback==AddOn;continue;}auto id=(uintptr_t)cmd.GetTexID();auto*sv=id==1?nullptr:(ID3D11ShaderResourceView*)id;for(unsigned i=0;i<cmd.ElemCount;i+=3){auto*q=&l->IdxBuffer[cmd.IdxOffset+i];Tri(l->VtxBuffer[q[0]+cmd.VtxOffset],l->VtxBuffer[q[1]+cmd.VtxOffset],l->VtxBuffer[q[2]+cmd.VtxOffset],cmd.ClipRect,sv?nullptr:&fi,sv,add);}}}
 FILE*o=fopen(("/tmp/im/"+pg+".ppm").c_str(),"wb");fprintf(o,"P6 %d %d 255\n",W,H);for(float x:fb)fputc(int(std::clamp(x,0.f,1.f)*255+.5f),o);fclose(o);}
