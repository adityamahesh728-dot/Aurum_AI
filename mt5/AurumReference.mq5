// Standalone read-only reference export. No trade permissions or account identifiers.
#property strict
string base="Aurum\\";
string stamp(datetime t){return TimeToString(t,TIME_DATE|TIME_SECONDS);}
bool allowed(){
   return _Symbol=="XAUUSD" && !MQLInfoInteger(MQL_TESTER)
      && AccountInfoString(ACCOUNT_SERVER)=="MetaQuotes-Demo"
      && AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO
      && TerminalInfoInteger(TERMINAL_CONNECTED);
}
bool writeRow(int f,MqlRates &r,int closed){
   return FileWrite(f,"MetaQuotes-Demo",_Symbol,stamp(r.time),
      DoubleToString(r.open,_Digits),DoubleToString(r.high,_Digits),
      DoubleToString(r.low,_Digits),DoubleToString(r.close,_Digits),
      r.tick_volume,r.real_volume,r.spread,closed)>0;
}
bool saveRates(ENUM_TIMEFRAMES tf,string label,datetime start,datetime stop){
   MqlRates rates[];
   int n=CopyRates(_Symbol,tf,start,stop,rates);
   if(n<=0 || n!=Bars(_Symbol,tf,start,stop) || !SeriesInfoInteger(_Symbol,tf,SERIES_SYNCHRONIZED)){
      Print("History unavailable: ",label," ",GetLastError());return false;
   }
   string path=base+label+"_"+IntegerToString((long)TimeGMT());
   int f=FileOpen(path+".tmp",FILE_WRITE|FILE_CSV|FILE_ANSI,',',CP_UTF8);
   if(f==INVALID_HANDLE)return false;
   bool ok=FileWrite(f,"broker","symbol","server_time","open","high","low","close","tick_volume","real_volume","spread","is_closed")>0;
   for(int i=0;i<n && ok;i++)ok=writeRow(f,rates[i],1);
   FileClose(f);
   return ok && FileMove(path+".tmp",0,path+".csv",0);
}
void OnStart(){
   if(!allowed()){Print("Use connected MetaQuotes-Demo XAUUSD");return;}
   datetime start=D'2026.11.23 00:00';
   ENUM_TIMEFRAMES frames[6]={PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_H1,PERIOD_H4,PERIOD_D1};
   string labels[6]={"reference_M1","reference_M5","reference_M15","reference_H1","reference_H4","reference_D1"};
   for(int i=0;i<6 && allowed();i++){
      datetime end=iTime(_Symbol,frames[i],0);
      if(end<=start || !saveRates(frames[i],labels[i],start,end-1))
         Print("Retry ",labels[i]," after loading history");
   }
   Print("Reference collection finished. Check exported files for each timeframe.");
}
