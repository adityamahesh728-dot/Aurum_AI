// Demo-only reference capture and resumable broker-wall M1 export.
#property strict
#property script_show_inputs
input datetime FromServer=0; // default one calendar year
input datetime UntilServer=0; // exclusive, default current M1 open
input int Samples=120;
input int PauseMs=750;
bool ready(){
 return _Symbol=="XAUUSD" && AccountInfoString(ACCOUNT_SERVER)=="MetaQuotes-Demo"
 && AccountInfoInteger(ACCOUNT_TRADE_MODE)==ACCOUNT_TRADE_MODE_DEMO
 && TerminalInfoInteger(TERMINAL_CONNECTED) && !MQLInfoInteger(MQL_TESTER) && !IsStopped();
}
string stamp(datetime t){return TimeToString(t,TIME_DATE|TIME_SECONDS);}
void studies(){
 int ids[13];
 ids[0]=iMA(_Symbol,PERIOD_M1,9,0,MODE_EMA,PRICE_CLOSE);
 ids[1]=iMA(_Symbol,PERIOD_M1,20,0,MODE_EMA,PRICE_CLOSE);
 ids[2]=iMA(_Symbol,PERIOD_M1,50,0,MODE_EMA,PRICE_CLOSE);
 ids[3]=iMA(_Symbol,PERIOD_M1,100,0,MODE_EMA,PRICE_CLOSE);
 ids[4]=iMA(_Symbol,PERIOD_M1,200,0,MODE_EMA,PRICE_CLOSE);
 ids[5]=iMA(_Symbol,PERIOD_M1,20,0,MODE_SMA,PRICE_CLOSE);
 ids[6]=iMA(_Symbol,PERIOD_M1,50,0,MODE_SMA,PRICE_CLOSE);
 ids[7]=iMA(_Symbol,PERIOD_M1,200,0,MODE_SMA,PRICE_CLOSE);
 ids[8]=iRSI(_Symbol,PERIOD_M1,14,PRICE_CLOSE);
 ids[9]=iMACD(_Symbol,PERIOD_M1,12,26,9,PRICE_CLOSE);
 ids[10]=iBands(_Symbol,PERIOD_M1,20,0,2,PRICE_CLOSE);
 ids[11]=iADXWilder(_Symbol,PERIOD_M1,14);
 ids[12]=iATR(_Symbol,PERIOD_M1,14);
 int fields[]={1,1,1,1,1,1,1,1,1,2,3,3,1};
 MqlRates rates[];
 if(CopyRates(_Symbol,PERIOD_M1,1,Samples,rates)!=Samples)return;
 string rows[];ArrayResize(rows,Samples);
 for(int k=0;k<Samples;k++)
    rows[k]="MetaQuotes-Demo,XAUUSD,M1,"+stamp(rates[k].time)+","+DoubleToString(rates[k].close,_Digits);
 for(int i=0;i<13 && ready();i++){
   if(ids[i]==INVALID_HANDLE)return;
   for(int j=0;j<fields[i];j++){
     double v[];
     if(CopyBuffer(ids[i],j,rates[0].time,rates[Samples-1].time,v)!=Samples)return;
     for(int k=0;k<Samples;k++){
       if(v[k]==EMPTY_VALUE || !MathIsValidNumber(v[k]))return;
       rows[k]+=","+DoubleToString(v[k],12);
     }
   }
   IndicatorRelease(ids[i]);
 }
 if(!ready())return;
 string base="Aurum\\studies_"+IntegerToString(TimeGMT());
 int f=FileOpen(base+".part",FILE_ANSI|FILE_WRITE|FILE_TXT,0,CP_UTF8);
 if(f==INVALID_HANDLE)return;
 bool ok=FileWriteString(f,"broker,symbol,frame,server_time,close,ema9,ema20,ema50,ema100,ema200,sma20,sma50,sma200,rsi,macd,signal,band_mid,upper,lower,adx,plus_di,minus_di,atr\r\n")>0;
 for(int i=0;i<Samples && ok;i++)ok=FileWriteString(f,rows[i]+"\r\n")>0;
 FileClose(f);
 if(ok)FileMove(base+".part",0,base+".csv",0);
}
void OnStart(){
 if(!ready()||Samples<1||Samples>500||PauseMs<500)return;
 studies();
 datetime active=iTime(_Symbol,PERIOD_M1,0);
 if(active==0 || !ready())return;
 datetime stop=UntilServer==0?active:UntilServer;
 MqlDateTime dt;TimeToStruct(stop,dt);dt.year--;if(dt.mon==2 && dt.day==29)dt.day=28;
 datetime start=FromServer==0?StructToTime(dt):FromServer;
 if(stop>active || start>=stop || start%60!=0 || stop%60!=0)return;
 string root="Aurum\\backfill\\";
 int meta=FileOpen(root+"availability_"+IntegerToString(TimeGMT())+".tsv",FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
 if(meta==INVALID_HANDLE)return;
 FileWrite(meta,"server","symbol","first_server","first_terminal","first_series","bars","maxbars","start","stop");
 FileWrite(meta,"MetaQuotes-Demo",_Symbol,stamp((datetime)SeriesInfoInteger(_Symbol,PERIOD_M1,SERIES_SERVER_FIRSTDATE)),stamp((datetime)SeriesInfoInteger(_Symbol,PERIOD_M1,SERIES_TERMINAL_FIRSTDATE)),stamp((datetime)SeriesInfoInteger(_Symbol,PERIOD_M1,SERIES_FIRSTDATE)),Bars(_Symbol,PERIOD_M1),TerminalInfoInteger(TERMINAL_MAXBARS),stamp(start),stamp(stop));
 FileClose(meta);
 // Work backwards. Stable UTC-independent week boundaries preserve checkpoints across reruns.
 for(datetime end=stop;end>start && ready();){
   datetime begin=(datetime)MathMax((long)start,((long)end-1)/604800*604800);
   string base=root+"MetaQuotes-Demo_XAUUSD_M1_"+IntegerToString(begin)+"_"+IntegerToString(end);
   if(FileIsExist(base+".tsv")){end=begin;continue;}
   Sleep(PauseMs);
   MqlRates bars[];
   int n=CopyRates(_Symbol,PERIOD_M1,begin,end-1,bars);
   if(n<=0 || !ready() || !SeriesInfoInteger(_Symbol,PERIOD_M1,SERIES_SYNCHRONIZED)
     || n!=Bars(_Symbol,PERIOD_M1,begin,end-1) || begin<SeriesInfoInteger(_Symbol,PERIOD_M1,SERIES_FIRSTDATE)){
        Print("Unconfirmed coverage at ",stamp(begin),". Check available history and Max bars.");break;}
   int f=FileOpen(base+".part",FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
   if(f==INVALID_HANDLE)return;
   bool ok=FileWrite(f,"<DATE>","<TIME>","<OPEN>","<HIGH>","<LOW>","<CLOSE>","<TICKVOL>","<VOL>","<SPREAD>")>0;
   for(int i=0;i<n && ok;i++){
     MqlRates r=bars[i];
     ok=r.time>=begin && r.time<end && r.time<active && FileWrite(f,TimeToString(r.time,TIME_DATE),TimeToString(r.time,TIME_SECONDS),DoubleToString(r.open,_Digits),DoubleToString(r.high,_Digits),DoubleToString(r.low,_Digits),DoubleToString(r.close,_Digits),r.tick_volume,r.real_volume,r.spread)>0;
   }
   FileClose(f);
   if(!ok || !ready() || !FileMove(base+".part",0,base+".tsv",0))return;
   end=begin;
 }
}
