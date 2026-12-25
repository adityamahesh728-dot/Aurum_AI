// Read-only MetaQuotes-Demo history. Broker wall time, exclusive end.
// Exporting requires no algorithmic trading permission.
#property strict
#property script_show_inputs
input datetime FromServer=D'2021.12.25 00:00';
input datetime UntilServer=D'2025.12.22 07:13';
input ENUM_TIMEFRAMES Frame=PERIOD_M1;
input bool AvailabilityOnly=true;
input int MaxBatches=12;
input int PauseMs=1000;
input bool ProbeTicks=false;
string root="Aurum\\history17\\";
string stamp(datetime t){return TimeToString(t,TIME_DATE|TIME_SECONDS);}
bool ready(){
 return _Symbol=="XAUUSD" && AccountInfoString(ACCOUNT_SERVER)=="MetaQuotes-Demo"
 && AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO
 && TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER) && !IsStopped();
}
bool publish(string path,MqlRates &bars[],int n,datetime begin,datetime stop,datetime active,int span){
 string temp=path+"."+IntegerToString(GetTickCount64())+".part";
 if(FileIsExist(temp))return false;
 int f=FileOpen(temp,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
 if(f==INVALID_HANDLE)return false;
 bool ok=FileWrite(f,"broker","symbol","frame","server_time","open","high","low","close","tick_volume","real_volume","spread","closed")>0;
 for(int i=0;i<n && ok;i++){
    MqlRates r=bars[i];
    ok= !IsStopped() && r.time>=begin && r.time<stop && r.time<active
      && r.time+span<=UntilServer && (i==0 || r.time>bars[i-1].time)
      && FileWrite(f,"MetaQuotes-Demo",_Symbol,StringSubstr(EnumToString(Frame),7),stamp(r.time),
      DoubleToString(r.open,_Digits),DoubleToString(r.high,_Digits),
      DoubleToString(r.low,_Digits),DoubleToString(r.close,_Digits),
      r.tick_volume,r.real_volume,r.spread,1)>0;
 }
 FileFlush(f);FileClose(f);
 return ok && ready() && FileMove(temp,0,path,0);
}
void OnStart(){
 if(!ready() || FromServer>=UntilServer || FromServer%60!=0 || UntilServer%60!=0
    || PauseMs<750 || MaxBatches<1 || MaxBatches>260
    || !(UntilServer<=D'2026.07.01' || FromServer>=D'2026.09.10')){
    Print("Invalid profile, range or protected overlap");return;
 }
 ENUM_TIMEFRAMES frames[]={PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_H1,PERIOD_H4,PERIOD_D1};
 bool supported=false;
 for(int i=0;i<6;i++)if(frames[i]==Frame)supported=true;
 if(!supported){Print("Unsupported frame");return;}
 string run=IntegerToString(TimeGMT())+"_"+IntegerToString(GetTickCount64());
 string name=root+"manifest_"+run+".tsv";
 if(FileIsExist(name))return;
 int log=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
 if(log==INVALID_HANDLE){Print("Cannot create manifest ",GetLastError());return;}
 FileWrite(log,"gmt","broker","symbol","frame","status","begin","stop","count","maxbars","server_first","terminal_first","series_first","active_excluded","error");
 for(int j=0;j<6 && ready();j++){
    ENUM_TIMEFRAMES tf=frames[j];
    datetime current=iTime(_Symbol,tf,0);
    FileWrite(log,stamp(TimeGMT()),"MetaQuotes-Demo",_Symbol,EnumToString(tf),"metadata",stamp(FromServer),stamp(UntilServer),
      Bars(_Symbol,tf),TerminalInfoInteger(TERMINAL_MAXBARS),
      SeriesInfoInteger(_Symbol,tf,SERIES_SERVER_FIRSTDATE),SeriesInfoInteger(_Symbol,tf,SERIES_TERMINAL_FIRSTDATE),
      SeriesInfoInteger(_Symbol,tf,SERIES_FIRSTDATE),current,0);
 }
 if(ProbeTicks && ready()){
    MqlTick ticks[];
    ResetLastError();
    int count=CopyTicks(_Symbol,ticks,COPY_TICKS_ALL,0,32);
    int err=GetLastError();
    FileWrite(log,stamp(TimeGMT()),"MetaQuotes-Demo",_Symbol,"TICK","recent sample",0,0,count,0,0,0,0,0,err);
 }
 FileFlush(log);
 if(AvailabilityOnly){FileClose(log);Print("Availability: ",name);return;}
 datetime active=iTime(_Symbol,Frame,0);
 int span=PeriodSeconds(Frame);
 if(active<=0 || UntilServer>active || UntilServer%span!=0){
    Print("Select an aligned end at or before latest bar open");FileClose(log);return;
 }
 int attempts=0;
 for(datetime end=UntilServer;end>FromServer && ready() && attempts<MaxBatches;){
    datetime begin=(datetime)MathMax((long)FromServer,((long)end-1)/604800*604800);
    string filename=root+"MQ17_"+StringSubstr(EnumToString(Frame),7)+"_"+IntegerToString(begin)+"_"+IntegerToString(end)+".tsv";
    if(FileIsExist(filename)){end=begin;continue;}
    attempts++;Sleep(PauseMs);
    if(!ready())break;
    MqlRates bars[];
    ResetLastError();
    int n=CopyRates(_Symbol,Frame,begin,end-1,bars);
    int code=GetLastError();
    bool synced=SeriesInfoInteger(_Symbol,Frame,SERIES_SYNCHRONIZED)!=0;
    datetime first=(datetime)SeriesInfoInteger(_Symbol,Frame,SERIES_FIRSTDATE);
    bool ok=n>0 && synced && first>0 && begin>=first && n==Bars(_Symbol,Frame,begin,end-1);
    if(ok)ok=publish(filename,bars,n,begin,end,active,span);
    FileWrite(log,stamp(TimeGMT()),"MetaQuotes-Demo",_Symbol,EnumToString(Frame),ok?"saved":"unconfirmed",stamp(begin),stamp(end),n,TerminalInfoInteger(TERMINAL_MAXBARS),0,0,first,active,code);
    FileFlush(log);
    if(!ok){Print("Unconfirmed ",stamp(begin)," to ",stamp(end)," count ",n," error ",code);break;}
    end=begin;
 }
 FileClose(log);Print("Check manifest ",name);
}
