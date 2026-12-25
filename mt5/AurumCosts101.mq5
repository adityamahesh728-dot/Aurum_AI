// Read-only, one-shot current specification snapshot. No account identifiers.
#property strict

void Property(int f, ENUM_SYMBOL_INFO_DOUBLE key)
{
   double value;
   if(SymbolInfoDouble(_Symbol,key,value))
      FileWrite(f,EnumToString(key),DoubleToString(value,10));
   else FileWrite(f,EnumToString(key),"unavailable");
}

void IntegerProperty(int f, ENUM_SYMBOL_INFO_INTEGER key)
{
   long value;
   if(SymbolInfoInteger(_Symbol,key,value)) FileWrite(f,EnumToString(key),value);
   else FileWrite(f,EnumToString(key),"unavailable");
}

void OnStart()
{
   if(_Symbol!="XAUUSD" || AccountInfoString(ACCOUNT_SERVER)!="MetaQuotes-Demo"
      || !TerminalInfoInteger(TERMINAL_CONNECTED) || MQLInfoInteger(MQL_TESTER)) return;
   datetime now=TimeGMT();
   MqlTick q={};
   if(now<=0 || !SymbolInfoTick(_Symbol,q)) return;
   string path="Aurum\\costs101_"+IntegerToString((long)now)+".tsv";
   if(FileIsExist(path)) return;
   int f=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI,'\t',CP_UTF8);
   if(f==INVALID_HANDLE){Print("Cannot open cost report ",GetLastError());return;}
   FileWrite(f,"source","MetaQuotes-Demo","XAUUSD");
   FileWrite(f,"computer_gmt",now);
   FileWrite(f,"server_quote",TimeToString(q.time,TIME_DATE|TIME_SECONDS),q.bid,q.ask,q.ask-q.bid);
   FileWrite(f,"profit_currency",SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT));
   IntegerProperty(f,SYMBOL_CHART_MODE);
   IntegerProperty(f,SYMBOL_DIGITS);
   IntegerProperty(f,SYMBOL_TRADE_MODE);
   IntegerProperty(f,SYMBOL_TRADE_STOPS_LEVEL);
   IntegerProperty(f,SYMBOL_SWAP_MODE);
   IntegerProperty(f,SYMBOL_SWAP_ROLLOVER3DAYS);
   Property(f,SYMBOL_POINT);
   Property(f,SYMBOL_TRADE_TICK_SIZE);
   Property(f,SYMBOL_TRADE_TICK_VALUE_PROFIT);
   Property(f,SYMBOL_TRADE_TICK_VALUE_LOSS);
   Property(f,SYMBOL_TRADE_CONTRACT_SIZE);
   Property(f,SYMBOL_SWAP_LONG);
   Property(f,SYMBOL_SWAP_SHORT);
   FileWrite(f,"commission","unverified");
   for(int d=0;d<7;d++){
      ENUM_DAY_OF_WEEK day=(ENUM_DAY_OF_WEEK)d;
      datetime a,b;
      for(uint i=0;SymbolInfoSessionQuote(_Symbol,day,i,a,b);i++)
         FileWrite(f,"quote",EnumToString(day),i,(long)a,(long)b);
      for(uint j=0;SymbolInfoSessionTrade(_Symbol,day,j,a,b);j++)
         FileWrite(f,"trade",EnumToString(day),j,(long)a,(long)b);
   }
   FileClose(f);
   Print("Saved ",path);
}
