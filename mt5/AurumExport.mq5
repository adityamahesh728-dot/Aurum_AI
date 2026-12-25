// Read-only demo exporter. Files are published after closing the handle.
#property strict
input string SymbolSuffix="";
input datetime HistoryFrom=0; // inclusive broker wall clock. 0 disables history
input datetime HistoryUntil=0; // exclusive. 0 means through startup
input bool Follow=true;
input string ExpectedServer="MetaQuotes-Demo";
string checkpoint;
string pair,server,root="Aurum\\";
datetime cursor,stopAt,nextLive;

int OnInit(){
   pair="XAUUSD"+SymbolSuffix;
   server=AccountInfoString(ACCOUNT_SERVER);
   if(MQLInfoInteger(MQL_TESTER) || AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO ||
      server!=ExpectedServer || HistoryFrom%60!=0 || HistoryUntil%60!=0 ||
      _Symbol!=pair || server=="" || StringFind(server,",")>=0 || StringFind(pair,",")>=0 ||
      (HistoryUntil>0 && HistoryUntil<=HistoryFrom) || _Digits>6)
      return INIT_PARAMETERS_INCORRECT;
   checkpoint="Aurum.M1."+server+"."+pair;
   if(StringLen(checkpoint)>63)return INIT_PARAMETERS_INCORRECT;
   cursor=HistoryFrom;
   nextLive=0;
   stopAt=HistoryUntil;
   return EventSetTimer(2)?INIT_SUCCEEDED:INIT_FAILED;
}
void OnDeinit(const int reason){EventKillTimer();}
string stamp(datetime t){return TimeToString(t,TIME_DATE|TIME_SECONDS);}
int writer(string name){
   return FileOpen(root+name+".tmp",FILE_WRITE|FILE_CSV|FILE_ANSI,',',CP_UTF8);
}
bool publish(int file,string name){
   FileClose(file);
   // Only the latest quote may replace a pending file.
   if(FileMove(root+name+".tmp",0,root+name+".csv",name=="quote"?FILE_REWRITE:0))return true;
   Print("Publish failed ",name," error ",GetLastError());
   return false;
}
// Only provisional prices. This filename never matches the closed-bar queue.
void formingSnapshot(){
   MqlRates rates[];
   if(CopyRates(pair,PERIOD_M1,0,1,rates)!=1)return;
   MqlRates r=rates[0];
   int f=writer("forming_ea");
   if(f==INVALID_HANDLE)return;
   if(!FileWrite(f,server,pair,stamp(r.time),DoubleToString(r.open,_Digits),
       DoubleToString(r.high,_Digits),DoubleToString(r.low,_Digits),
       DoubleToString(r.close,_Digits),r.tick_volume,r.real_volume,r.spread,0)){
      FileClose(f);return;
   }
   FileClose(f);
   if(!FileMove(root+"forming_ea.tmp",0,root+"forming.csv",FILE_REWRITE))
      Print("Forming snapshot unavailable ",GetLastError());
}
void snapshot(MqlTick &tick,bool connected){
   int f=writer("quote");
   if(f==INVALID_HANDLE)return;
   if(!FileWrite(f,"broker","symbol","server_time","bid","ask","spread","heartbeat_utc","connected") ||
      !FileWrite(f,server,pair,stamp(tick.time),DoubleToString(tick.bid,_Digits),
        DoubleToString(tick.ask,_Digits),DoubleToString(tick.ask-tick.bid,_Digits),
        (long)TimeGMT(),(int)connected)){FileClose(f);return;}
   publish(f,"quote");
}
// Inclusive start and exclusive end. Never include the current bar.
bool batch(datetime start,datetime finish){
   MqlRates rates[];
   ResetLastError();
   datetime last=finish-1;
   int n=CopyRates(pair,PERIOD_M1,start,last,rates);
   // Empty weekend windows require positive history evidence on both sides.
   if(n<=0 && SeriesInfoInteger(pair,PERIOD_M1,SERIES_SYNCHRONIZED)){
      int earlier=iBarShift(pair,PERIOD_M1,last,false);
      if(earlier>0 && iTime(pair,PERIOD_M1,earlier)>0 &&
         iTime(pair,PERIOD_M1,earlier)<start && iTime(pair,PERIOD_M1,earlier-1)>=finish)return true;
   }
   if(n<=0 || n!=Bars(pair,PERIOD_M1,start,last) || !SeriesInfoInteger(pair,PERIOD_M1,SERIES_SYNCHRONIZED)){
      Print("History unavailable, retrying ",stamp(start)," error ",GetLastError());
      return false;
   }

   string name="bars_"+IntegerToString((long)start)+"_"+IntegerToString((long)finish);
   if(FileIsExist(root+name+".csv"))return false;
   int f=writer(name);
   if(f==INVALID_HANDLE)return false;
   if(!FileWrite(f,"broker","symbol","server_time","open","high","low","close","tick_volume","real_volume","spread","is_closed")){
      FileClose(f);return false;
   }
   for(int i=0;i<n;i++){
      MqlRates r=rates[i];
      if(r.time+60>finish || !FileWrite(f,server,pair,stamp(r.time),DoubleToString(r.open,_Digits),
           DoubleToString(r.high,_Digits),DoubleToString(r.low,_Digits),DoubleToString(r.close,_Digits),
           r.tick_volume,r.real_volume,r.spread,1)){FileClose(f);return false;}
   }
   return publish(f,name);
}
// Current quote windows can differ from trade windows. Do not infer historical exceptions.
void sessionReport(){
   string path=root+"sessions_"+IntegerToString((long)TimeGMT())+".tsv";
   if(FileIsExist(path))return;
   int f=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
   if(f==INVALID_HANDLE){Print("Session report unavailable");return;}
   FileWrite(f,"server","symbol","weekday","type","index","start_s","end_s");
   for(int day=0;day<7;day++){
      ENUM_DAY_OF_WEEK weekday=(ENUM_DAY_OF_WEEK)day;
      datetime a=0,b=0;
      for(uint j=0;SymbolInfoSessionQuote(pair,weekday,j,a,b);j++)
         FileWrite(f,server,pair,EnumToString(weekday),"quote",j,(long)a,(long)b);
      for(uint k=0;SymbolInfoSessionTrade(pair,weekday,k,a,b);k++)
         FileWrite(f,server,pair,EnumToString(weekday),"trade",k,(long)a,(long)b);
   }
   FileClose(f);
}
void OnTimer(){
   if(AccountInfoString(ACCOUNT_SERVER)!=server || AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO)return;
   MqlTick tick={};
   bool ok=SymbolInfoTick(pair,tick);
   bool connected=ok && tick.time>0 && tick.bid>0 && tick.ask>=tick.bid && TerminalInfoInteger(TERMINAL_CONNECTED);
   if(connected)formingSnapshot();
   snapshot(tick,connected);
   if(!connected)return;
   datetime current=iTime(pair,PERIOD_M1,0);
   if(current<=0)return;
   if(nextLive==0){
      // Resume from the last published boundary, with one closed bar of overlap.
      datetime prior=iTime(pair,PERIOD_M1,1);
      if(prior<=0)return;
      nextLive=prior;
      if(Follow && GlobalVariableCheck(checkpoint)){
         datetime saved=(datetime)GlobalVariableGet(checkpoint);
         if(saved>0 && saved%60==0 && saved<prior)nextLive=saved;
      }
      sessionReport();
      if(stopAt==0 || stopAt>current)stopAt=current;
      stopAt-=stopAt%60;
   }
   if(Follow && nextLive<current){
      datetime edge=(datetime)MathMin((long)current,(long)nextLive+86400);
      if(batch(nextLive,edge)){
         nextLive=edge;
         if(GlobalVariableSet(checkpoint,(double)edge)==0)Print("Checkpoint write failed");
         GlobalVariablesFlush();
      }
   }
   if(cursor>0 && cursor<stopAt){
      datetime edge=(datetime)MathMin((long)stopAt,(long)cursor+86400);
      if(batch(cursor,edge))cursor=edge;
   }
}
