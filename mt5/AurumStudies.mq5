// Optional reference only. Snapshot completed M1 buffers without changing the chart.
#property strict
void OnStart(){
 if(_Symbol!="XAUUSD" || AccountInfoString(ACCOUNT_SERVER)!="MetaQuotes-Demo"
    || AccountInfoInteger(ACCOUNT_TRADE_MODE)!=ACCOUNT_TRADE_MODE_DEMO
    || !TerminalInfoInteger(TERMINAL_CONNECTED) || MQLInfoInteger(MQL_TESTER)) return;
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
 datetime stamp=iTime(_Symbol,PERIOD_M1,1);
 if(stamp<=0)return;
 string row="MetaQuotes-Demo,XAUUSD,M1,"+TimeToString(stamp,TIME_DATE|TIME_SECONDS)+","+DoubleToString(iClose(_Symbol,PERIOD_M1,1),_Digits);
 for(int i=0;i<13;i++){
    if(ids[i]==INVALID_HANDLE)return;
    for(int j=0;j<fields[i];j++){
       double v[];
       if(CopyBuffer(ids[i],j,stamp,1,v)!=1 || v[0]==EMPTY_VALUE || !MathIsValidNumber(v[0])){
          Print("Indicator not ready, retry after synchronization");return;
       }
       row+=","+DoubleToString(v[0],12);
    }
    IndicatorRelease(ids[i]);
 }
 if(stamp!=iTime(_Symbol,PERIOD_M1,1) || AccountInfoString(ACCOUNT_SERVER)!="MetaQuotes-Demo")return;
 string path="Aurum\\studies_"+IntegerToString((long)TimeGMT())+".csv";
 if(FileIsExist(path))return;
 int f=FileOpen(path,FILE_ANSI|FILE_WRITE|FILE_TXT,0,CP_UTF8);
 if(f==INVALID_HANDLE)return;
 FileWriteString(f,"broker,symbol,frame,server_time,close,ema9,ema20,ema50,ema100,ema200,sma20,sma50,sma200,rsi,macd,signal,band_mid,upper,lower,adx,plus_di,minus_di,atr\r\n"+row+"\r\n");
 FileClose(f);
 Print("Saved ",path);
}
