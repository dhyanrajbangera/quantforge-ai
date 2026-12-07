/** Reproducible browser-only simulation used by the public GitHub Pages showcase. */
export type DemoBar={timestamp:string;open:number;high:number;low:number;close:number;volume:number;symbol:string};
export type DemoBook={source:string;symbol:string;best_bid:number|null;best_ask:number|null;spread:number|null;depth:{bids:[number,number][];asks:[number,number][]}};

export function syntheticBars(count=300,seed=7):DemoBar[]{
  let state=seed>>>0;const random=()=>{state=(state*1664525+1013904223)>>>0;return state/4294967296};
  const normal=()=>Math.sqrt(-2*Math.log(Math.max(random(),1e-9)))*Math.cos(2*Math.PI*random());
  let price=100;const start=Date.UTC(2025,0,1);const bars:DemoBar[]=[];
  for(let i=0;i<count;i++){
    const open=price;const shock=.00015+.0002*Math.sin(i/35)+normal()*.008;
    const close=Math.max(.01,open*Math.exp(shock));const high=Math.max(open,close)*(1+Math.abs(normal()*.002));
    const low=Math.min(open,close)*(1-Math.min(.02,Math.abs(normal()*.002)));
    bars.push({symbol:'QF-DEMO',timestamp:new Date(start+i*60_000).toISOString(),open,high,low,close,volume:100+random()*900});price=close;
  }
  return bars;
}

export function initialBook():DemoBook{
  return {source:'browser-only seeded simulated exchange',symbol:'QF-DEMO',best_bid:99.9,best_ask:100.1,spread:.2,
    depth:{bids:[1,2,3,4,5].map(i=>[100-i*.1,10*i] as [number,number]),asks:[1,2,3,4,5].map(i=>[100+i*.1,8*i] as [number,number])}};
}

export function placeDemoOrder(book:DemoBook,order:{side:'buy'|'sell';order_type:'market'|'limit';quantity:number;limit_price:number|null}){
  const sides={bids:book.depth.bids.map(x=>[...x] as [number,number]),asks:book.depth.asks.map(x=>[...x] as [number,number])};
  const opposing=order.side==='buy'?sides.asks:sides.bids;opposing.sort((a,b)=>order.side==='buy'?a[0]-b[0]:b[0]-a[0]);
  let remaining=order.quantity;const fills:{price:number;quantity:number;side:string}[]=[];
  for(const level of opposing){
    const crosses=order.order_type==='market'||(order.side==='buy'?level[0]<=order.limit_price!:level[0]>=order.limit_price!);
    if(!crosses||remaining<=0)break;const quantity=Math.min(remaining,level[1]);if(quantity>0){fills.push({price:level[0],quantity,side:order.side});level[1]-=quantity;remaining-=quantity;}
  }
  const clean=(xs:[number,number][])=>xs.filter(x=>x[1]>1e-8);
  const target=order.side==='buy'?sides.bids:sides.asks;
  if(remaining>1e-8&&order.order_type==='limit')target.push([order.limit_price!,remaining]);
  sides.bids=clean(sides.bids).sort((a,b)=>b[0]-a[0]);sides.asks=clean(sides.asks).sort((a,b)=>a[0]-b[0]);
  const next:DemoBook={...book,depth:sides,best_bid:sides.bids[0]?.[0]??null,best_ask:sides.asks[0]?.[0]??null,
    spread:sides.bids.length&&sides.asks.length?sides.asks[0][0]-sides.bids[0][0]:null};
  const orderResult={order_id:`demo-${Date.now()}`,side:order.side,type:order.order_type,quantity:order.quantity,
    limit_price:order.limit_price,filled_quantity:order.quantity-remaining,remaining_quantity:remaining,
    status:remaining<1e-8?'filled':order.order_type==='limit'?'resting':'unfilled remainder canceled'};
  return {book:next,result:{...next,order:orderResult,fills}};
}

function summarize(equity:number[]){
  const start=equity[0]??100000,end=equity.at(-1)??start;let peak=start,maxDrawdown=0;
  for(const value of equity){peak=Math.max(peak,value);maxDrawdown=Math.max(maxDrawdown,(peak-value)/peak);}
  const returns=equity.slice(1).map((x,i)=>x/equity[i]-1);const avg=returns.length?returns.reduce((a,b)=>a+b,0)/returns.length:0;
  const sd=returns.length?Math.sqrt(returns.reduce((a,x)=>a+(x-avg)**2,0)/returns.length):0;
  const downside=returns.filter(x=>x<0);const downsideDeviation=downside.length?Math.sqrt(downside.reduce((a,x)=>a+x*x,0)/downside.length):0;
  const sorted=[...returns].sort((a,b)=>a-b);const historicalVaR=sorted.length?Math.max(0,-sorted[Math.floor((sorted.length-1)*.05)]):0;
  return {initial_equity:start,final_equity:end,total_return:end/start-1,max_drawdown:maxDrawdown,
    sharpe:sd?avg/sd*Math.sqrt(252):0,sortino:downsideDeviation?avg/downsideDeviation*Math.sqrt(252):0,var_95:historicalVaR};
}

export function runDemoBacktest(bars:DemoBar[],strategy:'momentum'|'mean_reversion',startingCash=100000){
  let cash=startingCash,position=0;const equity:number[]=[],trades:any[]=[];
  for(let i=0;i<bars.length;i++){
    const bar=bars[i];let target:number|null=null;
    if(strategy==='momentum'&&i>=23){const fast=bars.slice(i-7,i+1).reduce((s,b)=>s+b.close,0)/8;const slow=bars.slice(i-23,i+1).reduce((s,b)=>s+b.close,0)/24;target=fast>slow?1:-1;}
    if(strategy==='mean_reversion'&&i>=23){const values=bars.slice(i-23,i+1).map(b=>b.close);const avg=values.reduce((a,b)=>a+b,0)/24;const sd=Math.sqrt(values.reduce((a,x)=>a+(x-avg)**2,0)/24);const z=sd?(bar.close-avg)/sd:0;target=z>=1.7?-1:z<=-1.7?1:0;}
    if(target!==null&&i<bars.length-1){
      const delta=target-position;const next=bars[i+1];
      if(delta){const quantity=Math.min(Math.abs(delta),next.volume*.1);const side=delta>0?'buy':'sell';const price=next.open*(side==='buy'?1.0003:.9997);const fee=quantity*price*.0001;
        cash-=(side==='buy'?1:-1)*quantity*price+fee;position+=(side==='buy'?1:-1)*quantity;
        trades.push({order_id:String(trades.length+1),symbol:bar.symbol,side,quantity,price,fee,timestamp:next.timestamp});}
    }
    equity.push(cash+position*bar.close);
  }
  const drawdown:number[]=[];let peak=startingCash;for(const value of equity){peak=Math.max(peak,value);drawdown.push((peak-value)/peak);}
  return {source:'browser-only seeded synthetic data',strategy,metrics:summarize(equity),equity,drawdown,trades,bars_processed:bars.length};
}

export function pageDemoPayload(page:string){
  const bars=syntheticBars();const closes=bars.map(b=>b.close);const returns=closes.slice(1).map((x,i)=>x/closes[i]-1);
  if(page==='Order Book')return initialBook();
  if(page==='Live Market Simulator'||page==='Overview')return {source:'seeded browser synthetic data',symbol:'QF-DEMO',bars};
  if(page==='AI Research Lab')return {mode:'static public demo',prediction_claim:'Model training runs require the local Python API. No demo scores are fabricated.',feature_rows:bars.length,chronological_train_rows:240,chronological_test_rows:60,split:'first 80% train, final 20% test; no shuffling',model_baselines:['Random Forest','Histogram Gradient Boosting'],target:'next-bar return direction'};
  if(page==='Backtesting')return {source:'seeded browser synthetic data',strategy:'momentum',metrics:{},equity:[],trades:[]};
  if(page==='Strategy Lab'||page==='Portfolio Analytics')return {source:'browser-only seeded synthetic data',strategies:['momentum','mean_reversion'].map(name=>{const result=runDemoBacktest(bars,name as 'momentum'|'mean_reversion');return {name,metrics:result.metrics,equity:result.equity,trades:result.trades.length};})};
  if(page==='Risk Monitor'){
    const replay=runDemoBacktest(bars,'momentum');const current=bars.at(-1)!.close;const targetUnits=10;const returns=closes.slice(1).map((x,i)=>x/closes[i]-1);const mean=returns.reduce((a,b)=>a+b,0)/returns.length;
    const volatility=Math.sqrt(returns.reduce((a,x)=>a+(x-mean)**2,0)/returns.length)*Math.sqrt(252);
    const limits={max_position_units:1000,max_gross_exposure:250000,max_drawdown:.25,max_annualized_volatility:2};
    const exposure=Math.abs(targetUnits*current);const positionAllowed=targetUnits<=limits.max_position_units&&exposure<=limits.max_gross_exposure;
    const drawdownAllowed=replay.metrics.max_drawdown<=limits.max_drawdown;const volatilityAllowed=volatility<=limits.max_annualized_volatility;
    return {source:'browser-only seeded synthetic data',limits,proposed_position_units:targetUnits,mark_price:current,gross_exposure:exposure,max_drawdown_observed:replay.metrics.max_drawdown,annualized_volatility:volatility,
      position_check:{allowed:positionAllowed,reason:positionAllowed?'10-unit example position is within configured limits':'example position exceeds configured limits'},
      drawdown_check:{allowed:drawdownAllowed,reason:drawdownAllowed?'replayed drawdown is within the configured limit':'replayed drawdown exceeds the configured limit'},
      volatility_check:{allowed:volatilityAllowed,reason:volatilityAllowed?'observed volatility is within the configured limit':'observed volatility exceeds the configured limit'}};
  }
  if(page==='Experiment History')return {runs:[],note:'Public static demo does not save experiment history. Start the API locally to persist runs.'};
  if(page==='System Monitoring')return {status:'static demo',python:'API not connected',execution_mode:'browser simulation only',external_market_feeds:false,brokerage_connectors:false};
  return {source:'seeded browser synthetic data',observations:bars.length,return_mean:returns.reduce((a,b)=>a+b,0)/returns.length,return_volatility_annualized:0,anomalies:0,features:{return_1:returns.at(-1)??0,momentum_5:closes.at(-1)!/closes.at(-6)!-1,momentum_20:closes.at(-1)!/closes.at(-21)!-1}};
}
