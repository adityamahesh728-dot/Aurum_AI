// Read-only one-shot report for MetaQuotes-Demo. No account identifiers.
#property strict
string stamp(datetime t){return TimeToString(t,TIME_DATE|TIME_SECONDS);}
void OnStart(){
   string server=AccountInfoString(ACCOUNT_SERVER);
   if(server!="MetaQuotes-Demo" || _Symbol!="XAUUSD" || MQLInfoInteger(MQL_TESTER) ||
      !TerminalInfoInteger(TERMINAL_CONNECTED)){
      Print("Connect to MetaQuotes-Demo and run on XAUUSD.");return;
   }
   MqlRates rates[];
   MqlTick tick={};
   if(CopyRates(_Symbol,PERIOD_M1,1,1,rates)!=1 || !SymbolInfoTick(_Symbol,tick)){
      Print("Load M1 history, then run again.");return;
   }
   datetime estimate=TimeTradeServer();
   datetime gmt=TimeGMT();
   if(estimate<=0 || gmt<=0){Print("Clock unavailable.");return;}
   string name="Aurum\\diagnostic_"+IntegerToString((long)gmt)+".tsv";
   if(FileIsExist(name)){Print("Retry in one second.");return;}
   int f=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
   if(f==INVALID_HANDLE){Print("Cannot write diagnostic ",GetLastError());return;}
   FileWrite(f,"server",server);
   FileWrite(f,"server_estimate",stamp(estimate));
   FileWrite(f,"server_last_quote",stamp(TimeCurrent()));
   FileWrite(f,"gmt_computer",stamp(gmt));
   FileWrite(f,"offset_estimate_seconds",(long)estimate-(long)gmt);
   FileWrite(f,"symbol",_Symbol);
   FileWrite(f,"description",SymbolInfoString(_Symbol,SYMBOL_DESCRIPTION));
   FileWrite(f,"digits",_Digits);
   FileWrite(f,"point",DoubleToString(_Point,_Digits));
   FileWrite(f,"tick_server_time",stamp(tick.time));
   FileWrite(f,"bid",DoubleToString(tick.bid,_Digits));
   FileWrite(f,"ask",DoubleToString(tick.ask,_Digits));
   for(int day=0;day<7;day++){
      ENUM_DAY_OF_WEEK weekday=(ENUM_DAY_OF_WEEK)day;
      datetime begin=0,finish=0;
      uint n=0;
      while(SymbolInfoSessionTrade(_Symbol,weekday,n,begin,finish)){
         FileWrite(f,"session_seconds_from_midnight",EnumToString(weekday),n,(long)begin,(long)finish);
         n++;
      }
      if(n==0)FileWrite(f,"no_session_returned",EnumToString(weekday));
   }
   FileWrite(f,"M1","server_time","open","high","low","close","tick_volume","real_volume","spread_points");
   MqlRates r=rates[0];
   FileWrite(f,"previous",stamp(r.time),DoubleToString(r.open,_Digits),DoubleToString(r.high,_Digits),
      DoubleToString(r.low,_Digits),DoubleToString(r.close,_Digits),r.tick_volume,r.real_volume,r.spread);
   // Retrieve the original export's last minute only if a newer bar exists.
   datetime target=D'2026.12.21 09:21:00';
   if(r.time>=target && CopyRates(_Symbol,PERIOD_M1,target,target,rates)==1 && rates[0].time==target){
      r=rates[0];
      FileWrite(f,"export_tail",stamp(r.time),DoubleToString(r.open,_Digits),DoubleToString(r.high,_Digits),
         DoubleToString(r.low,_Digits),DoubleToString(r.close,_Digits),r.tick_volume,r.real_volume,r.spread);
   }else FileWrite(f,"export_tail_unconfirmed");
   FileClose(f);
   Print("Saved MQL5\\Files\\",name);
}
