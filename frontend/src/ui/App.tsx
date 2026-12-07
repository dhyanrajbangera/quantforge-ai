import { ChangeEvent, FormEvent, ReactNode, useCallback, useEffect, useMemo, useState } from 'react';
import createPlotlyComponent from 'react-plotly.js/factory';
import Plotly from 'plotly.js-basic-dist-min';
import { initialBook, pageDemoPayload, placeDemoOrder, runDemoBacktest, syntheticBars } from './demoData';

type Bar = { timestamp:string; open:number; high:number; low:number; close:number; volume:number; symbol?:string };
type Book = { source:string; symbol:string; best_bid:number|null; best_ask:number|null; spread:number|null; depth:{ bids:[number,number][]; asks:[number,number][] } };
type Backtest = { source:string; strategy:string; metrics:Record<string,number>; equity:number[]; drawdown:number[]; trades:Trade[]; bars_processed:number };
type Trade = { order_id:string; symbol:string; side:string; quantity:number; price:number; fee:number; timestamp:string };
type ModelScore = { name:string; metrics:{accuracy:number;macro_f1:number}; predictions:number[] };
type AIResult = { source:string; seed:number; run_id:string; training_rows:number; test_rows:number; train_start:string; train_end:string; test_start:string; test_end:string; features:string[]; target:string; baseline:{name:string;metrics:{accuracy:number;macro_f1:number}}; models:ModelScore[]; caveat:string };
type Experiment = { name:string; seed:number; metrics:Record<string,number>; created_at:string };
type Payload = Record<string,any>;
type User = { id:string; email:string; name:string; picture?:string|null };

const Plot=createPlotlyComponent(Plotly);
const publicDemo=import.meta.env.VITE_DEMO_MODE==='true';
const nav=[['Overview','Overview'],['Market simulator','Live Market Simulator'],['Depth of market','Order Book'],['Strategy lab','Strategy Lab'],['AI research lab','AI Research Lab'],['Backtester','Backtesting'],['Portfolio analytics','Portfolio Analytics'],['Risk monitor','Risk Monitor'],['Experiment history','Experiment History'],['System status','System Monitoring']];
const fmt=(n:unknown,digits=2)=>typeof n==='number'&&Number.isFinite(n)?n.toLocaleString(undefined,{maximumFractionDigits:digits}):'—';
const pct=(n:unknown)=>typeof n==='number'&&Number.isFinite(n)?`${(n*100).toFixed(2)}%`:'—';
const apiError=async(r:Response)=>{if(r.ok)return r.json();let body:any;try{body=await r.json()}catch{body=await r.text()};const detail=body?.detail;throw new Error(typeof detail==='string'?detail:Array.isArray(detail)?detail.map((e:any)=>e.msg).join(', '):'Request failed')};
const post=async<T,>(path:string,body:unknown):Promise<T>=>apiError(await fetch(path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}));

function parseCsv(text:string):Bar[]{
  const lines=text.replace(/^\uFEFF/,'').split(/\r?\n/).filter(x=>x.trim());
  if(lines.length<2)throw new Error('CSV needs a header and at least one row.');
  const headers=lines[0].split(',').map(x=>x.trim().toLowerCase());
  const find=(...names:string[])=>headers.findIndex(h=>names.includes(h));
  const ix={timestamp:find('timestamp','datetime','date','time'),open:find('open'),high:find('high'),low:find('low'),close:find('close'),volume:find('volume','vol')};
  if(Object.values(ix).some(i=>i<0))throw new Error('CSV columns required: timestamp, open, high, low, close, volume.');
  const bars=lines.slice(1).map((line,i)=>{
    const c=line.split(',').map(x=>x.trim());
    const bar={timestamp:c[ix.timestamp],open:Number(c[ix.open]),high:Number(c[ix.high]),low:Number(c[ix.low]),close:Number(c[ix.close]),volume:Number(c[ix.volume]),symbol:'QF-UPLOAD'};
    if(!bar.timestamp||Object.values(bar).some(v=>typeof v==='number'&&!Number.isFinite(v)))throw new Error(`Invalid numeric value on CSV line ${i+2}.`);
    return bar;
  });
  if(bars.length>5000)throw new Error('CSV is limited to 5,000 bars.');
  return bars;
}

export default function App(){
  const [authUser,setAuthUser]=useState<User|null>(null);
  const [authLoading,setAuthLoading]=useState(true);
  const [authScreen,setAuthScreen]=useState<'entry'|'login'>('entry');
  const [authError,setAuthError]=useState('');
  const [page,setPage]=useState('Overview');
  const [payload,setPayload]=useState<Payload|null>(null);
  const [loadError,setLoadError]=useState('');
  const [refresh,setRefresh]=useState(0);
  const [book,setBook]=useState<Book|null>(null);
  const [orderSide,setOrderSide]=useState<'buy'|'sell'>('buy');
  const [orderType,setOrderType]=useState<'market'|'limit'>('market');
  const [quantity,setQuantity]=useState('10');
  const [limitPrice,setLimitPrice]=useState('100.1');
  const [orderBusy,setOrderBusy]=useState(false);
  const [orderError,setOrderError]=useState('');
  const [orderLog,setOrderLog]=useState<any[]>([]);
  const [dataSource,setDataSource]=useState<'synthetic'|'csv'>('synthetic');
  const [csvBars,setCsvBars]=useState<Bar[]>([]);
  const [csvName,setCsvName]=useState('');
  const [csvError,setCsvError]=useState('');
  const [aiResult,setAiResult]=useState<AIResult|null>(null);
  const [aiBusy,setAiBusy]=useState(false);
  const [aiError,setAiError]=useState('');
  const [trainFraction,setTrainFraction]=useState('0.8');
  const [strategy,setStrategy]=useState('momentum');
  const [startingCash,setStartingCash]=useState('100000');
  const [backtest,setBacktest]=useState<Backtest|null>(null);
  const [btBusy,setBtBusy]=useState(false);
  const [btError,setBtError]=useState('');

  useEffect(()=>{
    if(publicDemo){setAuthLoading(false);return}
    fetch('/api/auth/status').then(apiError).then(result=>{
      setAuthUser(result.authenticated?result.user:null);
      if(result.authenticated)setAuthScreen('entry');
    }).catch(()=>setAuthError('The local research API is unavailable. Start the backend, then refresh.'))
      .finally(()=>setAuthLoading(false));
  },[]);

  const onGoogleCredential=useCallback(async(credential:string,nonce:string)=>{
    setAuthLoading(true);setAuthError('');
    try{const result=await post<{authenticated:boolean;user:User}>('/api/auth/google',{credential,nonce});setAuthUser(result.user);setAuthScreen('entry')}
    catch(e){setAuthError(e instanceof Error?e.message:'Google sign-in could not be verified.')}finally{setAuthLoading(false)}
  },[]);

  async function signOut(){
    try{await post('/api/auth/logout',{})}finally{setAuthUser(null);setPayload(null);setPage('Overview');setAuthScreen('entry')}
  }

  useEffect(()=>{
    if(!authUser)return;
    if(publicDemo){const demo=pageDemoPayload(page);setPayload(demo);setLoadError('');if(page==='Order Book')setBook(demo as Book);return}
    let active=true;
    const route:Record<string,string>={'Overview':'market','Live Market Simulator':'market','Order Book':'orderbook','Strategy Lab':'strategies','AI Research Lab':'ai','Backtesting':'backtest','Portfolio Analytics':'strategies','Risk Monitor':'risk','Experiment History':'experiments','System Monitoring':'system'};
    fetch(`/api/${route[page]}`).then(apiError).then(value=>{if(active){setPayload(value);setLoadError('');if(page==='Order Book')setBook(value)}}).catch(e=>{if(active){setLoadError(e instanceof Error?e.message:'Could not reach the API.');setPayload(null)}});
    return()=>{active=false};
  },[page,refresh,authUser]);

  const uploadedSource={source:dataSource,count:dataSource==='csv'?csvBars.length:300,...(dataSource==='csv'?{bars:csvBars}:{})};
  const marketBars:Bar[]=payload?.bars??[];
  const overviewStats=useMemo(()=>{
    if(!marketBars.length)return[];
    const first=marketBars[0].close,last=marketBars[marketBars.length-1].close;
    return [['Last mark',`$${fmt(last)}`],['Window return',pct(last/first-1)],['Bars',fmt(marketBars.length,0)],['Feed','Synthetic']] as [string,string][];
  },[marketBars]);

  async function submitOrder(event:FormEvent){
    event.preventDefault();setOrderBusy(true);setOrderError('');
    try{
      let result:any;
      if(publicDemo){const matched=placeDemoOrder(book??initialBook(),{side:orderSide,order_type:orderType,quantity:Number(quantity),limit_price:orderType==='limit'?Number(limitPrice):null});result=matched.result;setBook(matched.book)}
      else result=await post<any>('/api/orderbook/orders',{side:orderSide,order_type:orderType,quantity:Number(quantity),limit_price:orderType==='limit'?Number(limitPrice):null});
      setBook(result);setOrderLog(previous=>[{...result.order,fills:result.fills,at:new Date().toLocaleTimeString()},...previous].slice(0,8));
    }catch(e){setOrderError(e instanceof Error?e.message:'Order rejected.')}finally{setOrderBusy(false)}
  }
  async function resetBook(){setOrderError('');try{const value=publicDemo?initialBook():await post<Book>('/api/orderbook/reset',{});setBook(value);setOrderLog([])}catch(e){setOrderError(e instanceof Error?e.message:'Reset failed.')}}
  async function loadCsv(event:ChangeEvent<HTMLInputElement>){
    const file=event.target.files?.[0];if(!file)return;setCsvError('');
    try{const bars=parseCsv(await file.text());setCsvBars(bars);setCsvName(file.name);setDataSource('csv')}
    catch(e){setCsvBars([]);setCsvName('');setCsvError(e instanceof Error?e.message:'CSV could not be read.')}
  }
  async function compareModels(event:FormEvent){
    event.preventDefault();setAiBusy(true);setAiError('');setAiResult(null);
    try{if(publicDemo)throw new Error('Model fitting needs the Python API and optional ML packages. The public demo does not invent model scores.');const result=await post<AIResult>('/api/ai/compare',{...uploadedSource,train_fraction:Number(trainFraction),seed:7});setAiResult(result);if(page==='Experiment History')setRefresh(x=>x+1)}
    catch(e){setAiError(e instanceof Error?e.message:'Model comparison failed.')}finally{setAiBusy(false)}
  }
  async function runBacktest(event:FormEvent){
    event.preventDefault();setBtBusy(true);setBtError('');setBacktest(null);
    try{const bars=dataSource==='csv'?csvBars:publicDemo?syntheticBars(300):null;const result=publicDemo?runDemoBacktest(bars!.map(bar=>({...bar,symbol:bar.symbol??'QF-DEMO'})),strategy as 'momentum'|'mean_reversion',Number(startingCash)):await post<Backtest>('/api/backtest/run',{...uploadedSource,strategy,starting_cash:Number(startingCash)});setBacktest(result)}
    catch(e){setBtError(e instanceof Error?e.message:'Backtest failed.')}finally{setBtBusy(false)}
  }

  const title=page==='Live Market Simulator'?'Market simulator':page==='Order Book'?'Exchange simulator':page==='Backtesting'?'Strategy backtester':page;
  if(authLoading)return <LoadingScreen/>;
  if(!authUser)return authScreen==='entry'
    ?<EntryScreen apiError={authError} publicDemo={publicDemo} enter={()=>{setAuthError('');if(publicDemo)setAuthUser({id:'public-demo',email:'demo@quantforge.invalid',name:'Demo Visitor'});else setAuthScreen('login')}}/>
    :<LoginScreen error={authError} back={()=>{setAuthError('');setAuthScreen('entry')}} onCredential={onGoogleCredential}/>;
  return <div className="site-shell">
    <aside className="site-sidebar">
      <button className="site-brand" onClick={()=>setPage('Overview')}><span className="brand-icon">Q</span><span>QUANTFORGE<small>RESEARCH STUDIO</small></span></button>
      <div className="side-caption">WORKSPACE <span className="sim-dot">● SIMULATION</span></div>
      <nav className="site-nav">{nav.map(([label,dest],i)=><button key={dest} className={page===dest?'selected':''} onClick={()=>setPage(dest)}><span>{String(i+1).padStart(2,'0')}</span>{label}</button>)}</nav>
      <div className="side-safety"><b>SIMULATION ONLY</b><p>No broker connection.<br/>No real-money orders.</p><small>QUANTFORGE · v0.3.0</small></div>
    </aside>
    <main className="site-main">
      <header className="site-header"><div><span className="overline">ENGINEERING INTELLIGENCE FOR QUANTITATIVE MARKETS</span><h1>{title}</h1><p>Explore the whole research loop, from order matching to out-of-sample evaluation.</p></div><div className="header-tools"><span className="api-pill"><i/> {publicDemo?'BROWSER DEMO':payload?'API READY':'LOCAL API'}</span><button className="quiet-button" onClick={()=>publicDemo?setRefresh(x=>x+1):setRefresh(x=>x+1)}>↻ Refresh</button><button className="user-chip" onClick={publicDemo?undefined:signOut}>{authUser.picture?<img src={authUser.picture} alt=""/>:<span>{authUser.name.slice(0,1).toUpperCase()}</span>}{authUser.name.split(' ')[0]}{!publicDemo&&<small>Sign out</small>}</button></div></header>
      <div className="safety-banner"><span>◇</span><p><b>{publicDemo?'Public browser demo':'Local research environment'}</b><small>{publicDemo?'Synthetic demo data is generated in your browser. No sign-in, uploads, or experiments are sent to a server.':'Synthetic examples are labeled. Uploaded CSV data stays in this app process and is not saved as a market dataset.'}</small></p><span className="feed-label">{payload?.source??'READY TO EXPLORE'}</span></div>
      {loadError&&<div className="error-banner">API connection: {loadError}. Start it with <code>uvicorn quantforge.api.main:app --reload</code>.</div>}

      {page==='Overview'&&<Overview bars={marketBars} stats={overviewStats} go={setPage}/>}
      {page==='Live Market Simulator'&&<MarketPage data={payload} bars={marketBars}/>}
      {page==='Order Book'&&<ExchangePage book={book} side={orderSide} setSide={setOrderSide} type={orderType} setType={setOrderType} qty={quantity} setQty={setQuantity} price={limitPrice} setPrice={setLimitPrice} busy={orderBusy} error={orderError} log={orderLog} submit={submitOrder} reset={resetBook}/>}
      {page==='AI Research Lab'&&<AIPage result={aiResult} busy={aiBusy} error={aiError} compare={compareModels} dataSource={dataSource} setDataSource={setDataSource} loadCsv={loadCsv} csvName={csvName} csvBars={csvBars} csvError={csvError} trainFraction={trainFraction} setTrainFraction={setTrainFraction} publicDemo={publicDemo}/>}
      {page==='Backtesting'&&<BacktestPage result={backtest} busy={btBusy} error={btError} run={runBacktest} strategy={strategy} setStrategy={setStrategy} cash={startingCash} setCash={setStartingCash} dataSource={dataSource} setDataSource={setDataSource} loadCsv={loadCsv} csvName={csvName} csvBars={csvBars} csvError={csvError}/>}
      {page==='Strategy Lab'&&<StrategyPage data={payload}/>}
      {page==='Portfolio Analytics'&&<PortfolioPage data={payload}/>}
      {page==='Risk Monitor'&&<RiskPage data={payload}/>}
      {page==='Experiment History'&&<ExperimentsPage data={payload}/>}
      {page==='System Monitoring'&&<SystemPage data={payload}/>}
      <footer className="site-footer"><span>QUANTFORGE AI</span><span>OPEN RESEARCH FRAMEWORK · SYNTHETIC BY DEFAULT · NO LIVE TRADING</span></footer>
    </main>
  </div>;
}

function LoadingScreen(){return <div className="auth-loading"><span className="brand-icon">Q</span><b>QUANTFORGE AI</b><small>VERIFYING LOCAL SESSION</small><i/></div>}

function EntryScreen({apiError,publicDemo,enter}:{apiError:string;publicDemo:boolean;enter:()=>void}){
  return <div className="entry-shell"><header className="entry-header"><div className="entry-brand"><span className="brand-icon">Q</span><span>QUANTFORGE AI<small>ENGINEERING INTELLIGENCE FOR QUANTITATIVE MARKETS</small></span></div><div className="entry-header-right"><span className="entry-mode"><i/> {publicDemo?'PUBLIC DEMO':'RESEARCH SANDBOX'}</span>{!publicDemo&&<button className="quiet-button" onClick={enter}>Sign in</button>}</div></header>
    <main className="entry-main"><section className="entry-hero"><div className="entry-copy"><span className="entry-kicker">MARKET STRUCTURE · MODEL RESEARCH · PAPER REPLAY</span><h1>See how the<br/><em>market machine works.</em></h1><p>Step inside a quantitative research studio. Match orders in a price/time book, compare models on a true chronological holdout, then replay strategies with costs and risk controls in view.</p><button className="primary-button entry-cta" onClick={enter}>{publicDemo?'Launch the browser demo':'Enter the research studio'} <span>↗</span></button><small className="entry-footnote">{publicDemo?'Seeded synthetic data · runs in your browser':'Google sign-in required · Free and open-source research software'}</small>{apiError&&<div className="entry-error">{apiError}</div>}</div>
      <div className="entry-preview"><div className="preview-top"><span><i/> SIMULATED EXCHANGE</span><span>QF-DEMO · 15m</span></div><div className="preview-market"><div><small>LAST SIMULATED MARK</small><b>$102.84</b><span>+0.64% <i>▲</i></span></div><svg viewBox="0 0 400 120" preserveAspectRatio="none" aria-label="Decorative synthetic price path"><defs><linearGradient id="fill" x1="0" x2="0" y1="0" y2="1"><stop offset="0" stopColor="#25d6a2" stopOpacity=".24"/><stop offset="1" stopColor="#25d6a2" stopOpacity="0"/></linearGradient></defs><path d="M0 95 C22 84 30 98 48 75 S78 78 94 58 S120 64 141 46 S171 66 190 52 S220 73 244 42 S271 50 292 27 S321 51 339 23 S371 36 400 8 V120 H0Z" fill="url(#fill)"/><path d="M0 95 C22 84 30 98 48 75 S78 78 94 58 S120 64 141 46 S171 66 190 52 S220 73 244 42 S271 50 292 27 S321 51 339 23 S371 36 400 8" fill="none" stroke="#28d7a5" strokeWidth="2"/></svg></div><div className="preview-orderbook"><div className="preview-head"><b>DEPTH OF MARKET</b><span>LIVE SIM</span></div><div className="preview-columns"><span>SIZE</span><span>BID PRICE</span><span>ASK PRICE</span><span>SIZE</span></div>{[["420","102.82","102.86","390"],["255","102.80","102.88","480"],["610","102.78","102.90","320"],["180","102.76","102.92","225"]].map((r,i)=><div className="preview-row" key={i}><span>{r[0]}</span><b>{r[1]}</b><b>{r[2]}</b><span>{r[3]}</span></div>)}</div><div className="preview-bottom"><span>PRICE–TIME MATCHING</span><span>NO BROKER CONNECTION</span></div></div></section>
      <section className="entry-features">{[['01','Market microstructure','Submit market and limit orders into a working simulated exchange.'],['02','AI model experiments','Train tree baselines; compare them on later, held-out observations.'],['03','Strategy backtesting','Trace fills, fees, equity and drawdown across an OHLCV replay.']].map(([n,t,c])=><article key={n}><span>{n}</span><b>{t}</b><p>{c}</p></article>)}</section>
      <div className="entry-safety"><span>◇ SIMULATION ONLY</span><p>All examples are synthetic unless you upload a dataset. No brokerage, live market feed, or real-money execution is connected.</p><span>QUANTFORGE AI · v0.3.0</span></div>
    </main>
  </div>;
}

function LoginScreen({error,back,onCredential}:{error:string;back:()=>void;onCredential:(token:string,nonce:string)=>void}){
  return <div className="login-shell"><header className="entry-header"><button className="entry-brand plain-brand" onClick={back}><span className="brand-icon">Q</span><span>QUANTFORGE AI<small>RESEARCH STUDIO</small></span></button><button className="text-button" onClick={back}>← Back to entry</button></header><main className="login-main"><div className="login-aside"><span className="entry-kicker">A CLEARER VIEW OF THE MARKET</span><h1>Research with<br/><em>the whole system in view.</em></h1><p>Sign in to use the order book, AI research lab and strategy replay tools. Your session is verified by Google and signed locally by the API.</p><div className="login-assurances"><span>✓ TIME-ORDERED EVALUATION</span><span>✓ PAPER SIMULATION ONLY</span><span>✓ NO BROKER CREDENTIALS</span></div></div><section className="login-card"><span className="login-symbol">Q</span><span className="overline">WELCOME TO QUANTFORGE</span><h2>Sign in to continue</h2><p>Use your Google account to open your private research workspace.</p><GoogleLogin onCredential={onCredential}/>{error&&<div className="entry-error">{error}</div>}<div className="login-divider"><span>SECURE IDENTITY CHECK</span></div><small className="login-privacy">Google verifies your account. QUANTFORGE receives a verified sign-in token and keeps a short-lived session cookie on this device.</small><button className="text-button login-back" onClick={back}>Return to the entry screen</button></section></main><footer className="login-footer">QUANTFORGE AI <span>RESEARCH SOFTWARE · NO LIVE TRADING</span></footer></div>;
}

function GoogleLogin({onCredential}:{onCredential:(token:string,nonce:string)=>void}){
  const button=useState<HTMLDivElement|null>(null);
  const [scriptError,setScriptError]=useState('');
  const clientId=import.meta.env.VITE_GOOGLE_CLIENT_ID as string|undefined;
  const nonce=useState(()=>crypto.randomUUID())[0];
  useEffect(()=>{
    if(!clientId||!button[0])return;
    const mount=()=>{
      if(!window.google?.accounts.id){setScriptError('Google Identity Services did not load. Check your connection and try again.');return}
      window.google.accounts.id.initialize({client_id:clientId,nonce,callback:response=>{if(response.credential)onCredential(response.credential,nonce)},auto_select:false});
      window.google.accounts.id.renderButton(button[0]!,{theme:'filled_black',size:'large',shape:'rectangular',text:'continue_with',width:320,logo_alignment:'left'});
    };
    const prior=document.querySelector<HTMLScriptElement>('script[data-google-identity]');
    if(window.google?.accounts.id)mount();
    else if(prior)prior.addEventListener('load',mount,{once:true});
    else{const script=document.createElement('script');script.src='https://accounts.google.com/gsi/client';script.async=true;script.defer=true;script.dataset.googleIdentity='true';script.onload=mount;script.onerror=()=>setScriptError('Could not reach Google sign-in. Check your connection.');document.head.appendChild(script)}
  },[clientId,onCredential,button[0],nonce]);
  return <div className="google-wrap">{clientId?<><div className="google-button" ref={node=>button[1](node)}/>{scriptError&&<small className="google-hint error-hint">{scriptError}</small>}</>:<div className="google-unconfigured"><b>Google sign-in needs configuration</b><small>Set VITE_GOOGLE_CLIENT_ID in frontend/.env.local. Setup steps are in docs/LOGIN.md.</small></div>}</div>;
}

function PageIntro({eyebrow,title,copy}:{eyebrow:string;title:string;copy:string}){return <div className="page-intro"><div><span className="overline">{eyebrow}</span><h2>{title}</h2></div><p>{copy}</p></div>}
function StatGrid({items}:{items:[string,string][]}){return <div className="stat-grid">{items.map(([label,value])=><article className="stat-card" key={label}><span>{label}</span><b>{value}</b><small>COMPUTED IN THIS SESSION</small></article>)}</div>}
function Panel({eyebrow,title,children,className=''}:{eyebrow:string;title:string;children:ReactNode;className?:string}){return <section className={`surface ${className}`}><div className="surface-head"><div><span className="overline">{eyebrow}</span><h3>{title}</h3></div></div>{children}</section>}
function EquityChart({values,drawdown}:{values:number[];drawdown?:number[]}){
  if(!values.length)return <div className="blank-state">Run a backtest to generate an equity curve.</div>;
  return <Plot data={[{x:values.map((_,i)=>i+1),y:values,type:'scatter',mode:'lines',name:'Equity',line:{color:'#55e0be',width:2},fill:'tozeroy',fillcolor:'rgba(85,224,190,.07)',hovertemplate:'Bar %{x}<br>$%{y:,.2f}<extra>Equity</extra>'},...(drawdown?.length?[{x:drawdown.map((_,i)=>i+1),y:drawdown.map(x=>-x*100),type:'scatter',mode:'lines',name:'Drawdown %',yaxis:'y2',line:{color:'#ff7488',width:1.3},hovertemplate:'Bar %{x}<br>%{y:.2f}%<extra>Drawdown</extra>'} as any]:[])]} layout={{autosize:true,paper_bgcolor:'transparent',plot_bgcolor:'transparent',font:{color:'#8997aa',family:'Inter, sans-serif',size:10},margin:{l:60,r:45,t:15,b:42},xaxis:{title:{text:'Chronological bar'},gridcolor:'#202b39',zerolinecolor:'#202b39'},yaxis:{title:{text:'Portfolio value'},tickprefix:'$',gridcolor:'#202b39',zerolinecolor:'#202b39'},yaxis2:{title:{text:'Drawdown'},overlaying:'y',side:'right',ticksuffix:'%',showgrid:false,range:[-Math.max(5,Math.max(...(drawdown??[0]))*120),0]},legend:{orientation:'h',y:1.12,x:0},showlegend:true}} config={{displayModeBar:false,responsive:true}} useResizeHandler style={{width:'100%',height:'320px'}}/>;
}
function PriceChart({bars}:{bars:Bar[]}){return bars.length<2?<div className="blank-state">Waiting for market bars.</div>:<Plot data={[{x:bars.map(b=>b.timestamp),y:bars.map(b=>b.close),type:'scatter',mode:'lines',name:'Synthetic close',line:{color:'#62a6ff',width:2},fill:'tozeroy',fillcolor:'rgba(98,166,255,.06)',hovertemplate:'%{x}<br>$%{y:.2f}<extra></extra>'}]} layout={{autosize:true,paper_bgcolor:'transparent',plot_bgcolor:'transparent',font:{color:'#8997aa',size:10},margin:{l:55,r:18,t:12,b:42},xaxis:{gridcolor:'#202b39'},yaxis:{gridcolor:'#202b39',tickprefix:'$'}}} config={{displayModeBar:false,responsive:true}} useResizeHandler style={{width:'100%',height:'320px'}}/>;}

function Overview({bars,stats,go}:{bars:Bar[];stats:[string,string][];go:(page:string)=>void}){
  const links=[['01','Inspect the book','Place a market or limit order and watch price/time matching update depth and fills.','Order Book'],['02','Compare models','Train two tree baselines on a time-ordered split and compare them to a train-only benchmark.','AI Research Lab'],['03','Replay a strategy','Choose a strategy, capital and data source; inspect fills, costs, equity and drawdown.','Backtesting']];
  return <><section className="hero"><div className="hero-copy"><span className="hero-chip"><i/> RESEARCH MODE · SEED 7</span><h2>Markets are systems.<br/><em>Make every layer visible.</em></h2><p>Explore a working microstructure sandbox, run machine-learning experiments without shuffling time, and replay strategies through a cost-aware paper engine.</p><div className="hero-actions"><button className="primary-button" onClick={()=>go('Order Book')}>Open the exchange <span>↗</span></button><button className="text-button" onClick={()=>go('AI Research Lab')}>Explore the AI lab →</button></div></div><div className="hero-visual"><div className="visual-orbit orbit-a"/><div className="visual-orbit orbit-b"/><div className="visual-core"><span>QF</span><small>MARKET<br/>ENGINE</small></div><div className="float-label label-book"><i/> PRICE · TIME<br/><b>ORDER MATCHING</b></div><div className="float-label label-ai">AI / RESEARCH<br/><b>CHRONOLOGICAL SPLIT</b></div><div className="float-label label-risk">RISK GATES <b>INDEPENDENT</b></div></div></section>
  <StatGrid items={stats.length?stats:[['Last mark','—'],['Window return','—'],['Bars','—'],['Feed','Synthetic']]}/>
  <div className="two-col"><Panel eyebrow="MARKET REPLAY · SEEDED OHLCV" title="A reproducible market path"><PriceChart bars={bars}/></Panel><Panel eyebrow="HOW IT WORKS" title="Three connected research tools"><div className="steps-list">{links.map(([n,title,copy,dest])=><button className="step-link" key={n} onClick={()=>go(dest)}><span>{n}</span><div><b>{title}</b><small>{copy}</small></div><i>↗</i></button>)}</div></Panel></div>
  <div className="disclaimer-line">Synthetic prices are generated for software demonstration only. Model scores and backtest returns are historical sample results, not forecasts.</div></>;
}

function MarketPage({data,bars}:{data:Payload|null;bars:Bar[]}){
  return <><PageIntro eyebrow="MARKET DATA → EVENT REPLAY" title="A market stream you can inspect" copy="The same seeded OHLCV bars feed feature engineering, strategy signals and next-bar execution. Refresh to replay the deterministic sample."/><StatGrid items={[["Source",data?.source??"Synthetic"],["Symbol",data?.symbol??"QF-DEMO"],["Bars",fmt(bars.length,0)],["Timestamp",bars.at(-1)?.timestamp??"—"]]}/><div className="two-col"><Panel eyebrow="REPLAY STREAM" title="Synthetic candle closes"><PriceChart bars={bars}/></Panel><Panel eyebrow="BAR STRUCTURE" title="Latest OHLCV"><div className="data-table"><div><span>OPEN</span><b>${fmt(bars.at(-1)?.open)}</b></div><div><span>HIGH</span><b>${fmt(bars.at(-1)?.high)}</b></div><div><span>LOW</span><b>${fmt(bars.at(-1)?.low)}</b></div><div><span>CLOSE</span><b>${fmt(bars.at(-1)?.close)}</b></div><div><span>VOLUME</span><b>{fmt(bars.at(-1)?.volume)}</b></div></div><p className="muted-copy">Bars use UTC timestamps and fixed random seed 7. No live data provider is connected.</p></Panel></div></>;
}

function ExchangePage({book,side,setSide,type,setType,qty,setQty,price,setPrice,busy,error,log,submit,reset}:{book:Book|null;side:'buy'|'sell';setSide:(x:'buy'|'sell')=>void;type:'market'|'limit';setType:(x:'market'|'limit')=>void;qty:string;setQty:(x:string)=>void;price:string;setPrice:(x:string)=>void;busy:boolean;error:string;log:any[];submit:(e:FormEvent)=>void;reset:()=>void}){
  const depth=book?.depth;const maxSize=Math.max(1,...(depth?.bids??[]).map(x=>x[1]),...(depth?.asks??[]).map(x=>x[1]));
  return <><PageIntro eyebrow="MARKET MICROSTRUCTURE SIMULATOR" title="A functioning, inspectable exchange" copy="Submit simulated market and limit orders. The in-memory matching engine consumes the best opposing price first, then FIFO time priority."/><div className="exchange-grid"><Panel eyebrow="PRICE · TIME PRIORITY" title="Depth of market" className="dom-panel"><div className="dom-totals"><span>BEST BID <b className="buy-text">${fmt(book?.best_bid,2)}</b></span><span>SPREAD <b>${fmt(book?.spread,3)}</b></span><span>BEST ASK <b className="sell-text">${fmt(book?.best_ask,2)}</b></span></div><div className="dom-columns"><span>SIZE</span><span>PRICE</span><span>DEPTH</span></div><div className="depth-side asks">{[...(depth?.asks??[])].reverse().map(([p,q],i)=><div className="depth-row" key={`a${i}`}><span>{fmt(q,2)}</span><b>${fmt(p,2)}</b><div><i style={{width:`${Math.min(100,q/maxSize*100)}%`}}/></div></div>)}</div><div className="spread-line"><span>SIMULATED SPREAD</span><b>${fmt(book?.spread,3)}</b></div><div className="depth-side bids">{(depth?.bids??[]).map(([p,q],i)=><div className="depth-row" key={`b${i}`}><span>{fmt(q,2)}</span><b>${fmt(p,2)}</b><div><i style={{width:`${Math.min(100,q/maxSize*100)}%`}}/></div></div>)}</div><div className="book-foot">Process-local order book · reset restores seeded depth</div></Panel>
    <div className="exchange-right"><Panel eyebrow="PAPER ORDER TICKET" title="Send an order"><form className="order-form" onSubmit={submit}><div className="segmented"><button type="button" className={side==='buy'?'active buy-active':''} onClick={()=>setSide('buy')}>Buy</button><button type="button" className={side==='sell'?'active sell-active':''} onClick={()=>setSide('sell')}>Sell</button></div><label>Order type<select value={type} onChange={e=>setType(e.target.value as 'market'|'limit')}><option value="market">Market · execute now</option><option value="limit">Limit · rest if not crossed</option></select></label><label>Quantity (units)<input type="number" min="0.01" step="0.01" value={qty} onChange={e=>setQty(e.target.value)} required/></label>{type==='limit'&&<label>Limit price<input type="number" min="0.01" step="0.01" value={price} onChange={e=>setPrice(e.target.value)} required/></label>}<button className="primary-button full" disabled={busy}>{busy?'Matching…':`Submit ${side} order`} <span>→</span></button>{error&&<p className="inline-error">{error}</p>}<p className="form-note">Simulated matching only. Market-order remainder is canceled; unmatched limit quantity joins the book.</p></form></Panel><Panel eyebrow="RECENT MATCHES" title="Fill tape"><div className="tape">{log.length?log.map((row,i)=><div className="tape-row" key={`${row.order_id}-${i}`}><span className={row.side==='buy'?'buy-text':'sell-text'}>{row.side.toUpperCase()}</span><b>{row.quantity} @ ${fmt(row.fills?.[0]?.price??row.limit_price??0,2)}</b><small>{row.status} · {row.at}</small></div>):<div className="blank-state">Order fills and resting orders will appear here.</div>}</div></Panel><button className="quiet-button reset-button" onClick={reset}>↻ Reset demo book</button></div></div></>;
}

function DataSourcePicker({source,setSource,loadCsv,csvName,csvBars,csvError,minimum=60}:{source:'synthetic'|'csv';setSource:(s:'synthetic'|'csv')=>void;loadCsv:(e:ChangeEvent<HTMLInputElement>)=>void;csvName:string;csvBars:Bar[];csvError:string;minimum?:number}){
  return <div className="source-picker"><span className="field-title">DATASET</span><div className="source-options"><button type="button" className={source==='synthetic'?'chosen':''} onClick={()=>setSource('synthetic')}><b>Seeded synthetic</b><small>Reproducible, 300 bars</small></button><button type="button" className={source==='csv'?'chosen':''} onClick={()=>setSource('csv')}><b>Your historical CSV</b><small>Local file, up to 5,000 bars</small></button></div>{source==='csv'&&<label className="file-control">Choose OHLCV CSV<input type="file" accept=".csv,text/csv" onChange={loadCsv}/></label>}{source==='csv'&&<div className={csvError?'inline-error':'file-status'}>{csvError|| (csvName?`${csvName} · ${csvBars.length} bars${csvBars.length<minimum?` · need at least ${minimum}`:''}`:'CSV columns: timestamp, open, high, low, close, volume')}</div>}<small className="privacy-note">Uploaded data is sent only to the local research API for this run and isn’t persisted.</small></div>;
}

function AIPage({result,busy,error,compare,dataSource,setDataSource,loadCsv,csvName,csvBars,csvError,trainFraction,setTrainFraction,publicDemo}:{result:AIResult|null;busy:boolean;error:string;compare:(e:FormEvent)=>void;dataSource:'synthetic'|'csv';setDataSource:(s:'synthetic'|'csv')=>void;loadCsv:(e:ChangeEvent<HTMLInputElement>)=>void;csvName:string;csvBars:Bar[];csvError:string;trainFraction:string;setTrainFraction:(x:string)=>void;publicDemo:boolean}){
  const chart=result?[{x:[result.baseline.name,...result.models.map(m=>m.name)],y:[result.baseline.metrics.accuracy,...result.models.map(m=>m.metrics.accuracy)].map(x=>x*100),type:'bar',marker:{color:['#8391a8','#5bdabb','#70a8ff']},hovertemplate:'%{x}<br>%{y:.1f}% accuracy<extra></extra>'} as any]:[];
  return <><PageIntro eyebrow="AI RESEARCH LAB · TRAIN → TEST → COMPARE" title="Run real, time-ordered model experiments" copy="Train Random Forest and gradient-boosted trees on trailing features. Compare both against a majority-class baseline learned only from training rows."/><div className="research-grid"><Panel eyebrow="EXPERIMENT SETUP" title="Define the evaluation"><form className="research-form" onSubmit={compare}><DataSourcePicker source={dataSource} setSource={setDataSource} loadCsv={loadCsv} csvName={csvName} csvBars={csvBars} csvError={csvError}/><label className="field-label">Training share <select value={trainFraction} onChange={e=>setTrainFraction(e.target.value)}><option value="0.7">70% train · 30% test</option><option value="0.8">80% train · 20% test</option><option value="0.9">90% train · 10% test</option></select></label><div className="split-illustration"><div style={{width:`${Number(trainFraction)*100}%`}}>TRAIN · EARLIER</div><div style={{width:`${(1-Number(trainFraction))*100}%`}}>TEST · LATER</div></div><button className="primary-button full" disabled={publicDemo||busy||dataSource==='csv'&&csvBars.length<60}>{busy?'Training and scoring…':publicDemo?'Model training needs local API':'Train & compare models'} <span>→</span></button>{publicDemo&&<p className="form-note">The public GitHub Pages demo has no Python server. Run the project locally to train models and view real held-out scores.</p>}{error&&<div className="inline-error">{error}</div>}<p className="form-note">Uses return and trailing-momentum features. The label is the next bar’s return direction. No row shuffling or future-price claim.</p></form></Panel><Panel eyebrow="WHAT THE MODEL SEES" title="Past-only features"><div className="feature-stack">{[['return_1','Most recent observed return'],['momentum_5','Five-bar trailing momentum'],['momentum_20','Twenty-bar trailing momentum']].map(([key,desc],i)=><div className="feature-row" key={key}><span>0{i+1}</span><code>{key}</code><small>{desc}</small></div>)}</div><div className="chronology-note"><b>Chronology guard</b><p>Features stop at bar t. The target is the direction from t to t+1. The final chronological slice stays held out until scoring.</p></div></Panel></div>
    {result&&<><div className="result-heading"><div><span className="overline">EXPERIMENT {result.run_id}</span><h3>Out-of-sample comparison</h3></div><span className="result-source">{result.source} · seed {result.seed}</span></div><div className="two-col ai-results"><Panel eyebrow="HELD-OUT TEST ACCURACY" title={`${result.test_rows} later observations`}><Plot data={chart} layout={{autosize:true,paper_bgcolor:'transparent',plot_bgcolor:'transparent',font:{color:'#8997aa',size:10},margin:{l:20,r:20,t:15,b:60},yaxis:{range:[0,100],ticksuffix:'%',gridcolor:'#202b39'},xaxis:{gridcolor:'#202b39'},showlegend:false}} config={{displayModeBar:false,responsive:true}} useResizeHandler style={{width:'100%',height:'290px'}}/></Panel><Panel eyebrow="TEMPORAL SPLIT" title="Training and test windows"><div className="timeline"><div><span>TRAINING START</span><b>{result.train_start}</b></div><div className="timeline-rule"><i/></div><div><span>TRAINING END</span><b>{result.train_end}</b></div><div className="test-band"><span>HELD-OUT TEST WINDOW</span><b>{result.test_start} → {result.test_end}</b></div></div><div className="metric-table"><div className="metric-head"><span>MODEL</span><span>ACCURACY</span><span>MACRO F1</span></div>{[{name:result.baseline.name,metrics:result.baseline.metrics},...result.models].map(row=><div className="metric-line" key={row.name}><b>{row.name}</b><span>{pct(row.metrics.accuracy)}</span><span>{pct(row.metrics.macro_f1)}</span></div>)}</div></Panel></div><p className="result-caveat">{result.caveat}</p></>}</>;
}

function BacktestPage({result,busy,error,run,strategy,setStrategy,cash,setCash,dataSource,setDataSource,loadCsv,csvName,csvBars,csvError}:{result:Backtest|null;busy:boolean;error:string;run:(e:FormEvent)=>void;strategy:string;setStrategy:(s:string)=>void;cash:string;setCash:(s:string)=>void;dataSource:'synthetic'|'csv';setDataSource:(s:'synthetic'|'csv')=>void;loadCsv:(e:ChangeEvent<HTMLInputElement>)=>void;csvName:string;csvBars:Bar[];csvError:string}){
  return <><PageIntro eyebrow="CHRONOLOGICAL STRATEGY BACKTESTER" title="Replay signals through simulated execution" copy="Signals made after a bar can fill only on the next bar. Review volume-capped fills, spread, slippage, fees, portfolio equity and drawdown together."/><Panel eyebrow="RUN CONFIGURATION" title="Choose the experiment"><form className="backtest-form" onSubmit={run}><label className="field-label">Strategy<select value={strategy} onChange={e=>setStrategy(e.target.value)}><option value="momentum">Momentum · 8 / 24 bars</option><option value="mean_reversion">Mean reversion · 24-bar z-score</option></select></label><label className="field-label">Starting cash<input type="number" min="100" max="100000000" step="100" value={cash} onChange={e=>setCash(e.target.value)}/></label><DataSourcePicker source={dataSource} setSource={setDataSource} loadCsv={loadCsv} csvName={csvName} csvBars={csvBars} csvError={csvError} minimum={20}/><button className="primary-button" disabled={busy||dataSource==='csv'&&csvBars.length<20}>{busy?'Replaying bars…':'Run backtest'} <span>→</span></button></form>{error&&<div className="inline-error">{error}</div>}</Panel>
  {result&&<><div className="result-heading"><div><span className="overline">{result.source} · {result.bars_processed} bars</span><h3>{result.strategy.replaceAll('_',' ')} results</h3></div><span className="result-source">Next-bar fills · spread, slippage & fees</span></div><StatGrid items={[["Ending equity",`$${fmt(result.metrics.final_equity)}`],["Total return",pct(result.metrics.total_return)],["Max drawdown",pct(result.metrics.max_drawdown)],["Executed fills",fmt(result.trades.length,0)]]}/><div className="two-col"><Panel eyebrow="ACCOUNTING TRACE" title="Equity and drawdown"><EquityChart values={result.equity} drawdown={result.drawdown}/></Panel><Panel eyebrow="SIMULATED EXECUTION" title={`Fills · ${result.trades.length}`}><TradeTable trades={result.trades}/></Panel></div></>}</>;
}

function TradeTable({trades}:{trades:Trade[]}){return <div className="trade-table"><div className="trade-row trade-head"><span>TIME</span><span>SIDE / SIZE</span><span>PRICE</span><span>FEE</span></div>{trades.length?trades.slice(0,40).map((t,i)=><div className="trade-row" key={`${t.order_id}-${i}`}><span>{new Date(t.timestamp).toLocaleString()}</span><span className={t.side==='buy'?'buy-text':'sell-text'}>{t.side.toUpperCase()} {fmt(t.quantity,3)}</span><span>${fmt(t.price,3)}</span><span>${fmt(t.fee,3)}</span></div>):<div className="blank-state">No fills for this run.</div>}</div>}
function StrategyPage({data}:{data:Payload|null}){return <><PageIntro eyebrow="STRATEGY PLUGINS" title="Compare independent strategy rules" copy="Strategies share the same chronological candle replay, execution assumptions, and performance metrics."/><div className="strategy-cards">{(data?.strategies??[]).map((s:any)=><Panel eyebrow="SYNTHETIC BACKTEST" title={s.name.replaceAll('_',' ')} key={s.name}><div className="strategy-kpis"><span>Return <b>{pct(s.metrics?.total_return)}</b></span><span>Max DD <b>{pct(s.metrics?.max_drawdown)}</b></span><span>Sharpe <b>{fmt(s.metrics?.sharpe)}</b></span><span>Fills <b>{fmt(s.trades,0)}</b></span></div><p className="muted-copy">{s.description??'Seeded synthetic sample · next-bar simulated fills.'}</p></Panel>)}</div></>}
function PortfolioPage({data}:{data:Payload|null}){const strategies=data?.strategies??[];return <><PageIntro eyebrow="PORTFOLIO ANALYTICS" title="Read performance beside risk" copy="The same account-level replay reports return, drawdown, Sharpe and Sortino metrics for each configured strategy."/><div className="strategy-cards">{strategies.slice(0,2).map((s:any)=><Panel eyebrow="ACCOUNT TRACE" title={s.name.replaceAll('_',' ')} key={s.name}><div className="strategy-kpis"><span>Initial <b>${fmt(s.metrics?.initial_equity)}</b></span><span>Final <b>${fmt(s.metrics?.final_equity)}</b></span><span>Return <b>{pct(s.metrics?.total_return)}</b></span><span>Drawdown <b>{pct(s.metrics?.max_drawdown)}</b></span></div><EquityChart values={s.equity??[]}/></Panel>)}</div></>}
function RiskPage({data}:{data:Payload|null}){return <><PageIntro eyebrow="INDEPENDENT RISK CONTROLS" title="Risk gates sit outside the strategy" copy="A strategy proposes a target; risk checks position, gross exposure, drawdown and annualized volatility before simulated action."/><Panel eyebrow="DEFAULT SIMULATION LIMITS" title="Current controls"><div className="risk-list">{Object.entries(data?.limits??{}).map(([k,v])=><div className="risk-row" key={k}><span>{k.replaceAll('_',' ')}</span><b>{fmt(v)}</b></div>)}{Object.entries(data??{}).filter(([,v]:any)=>v&&typeof v==='object'&&'allowed'in v).map(([k,v]:any)=><div className="risk-row" key={k}><span>{k.replaceAll('_',' ')}</span><b className={v.allowed?'buy-text':'sell-text'}>{v.allowed?'WITHIN LIMIT':v.reason}</b></div>)}</div></Panel></>}
function ExperimentsPage({data}:{data:Payload|null}){const runs:Experiment[]=data?.runs??[];return <><PageIntro eyebrow="REPRODUCIBLE EXPERIMENT HISTORY" title="Keep model runs inspectable" copy="Completed AI comparisons save their seed, timestamp and held-out metrics to a local JSONL ledger."/><Panel eyebrow="LOCAL RUN LEDGER" title={`${runs.length} saved run${runs.length===1?'':'s'}`}><div className="experiment-list">{runs.length?runs.map((r,i)=><article className="experiment-row" key={`${r.created_at}-${i}`}><div><b>{r.name}</b><small>{new Date(r.created_at).toLocaleString()} · seed {r.seed}</small></div><div className="experiment-metrics">{Object.entries(r.metrics).map(([k,v])=><span key={k}>{k.replaceAll('_',' ')} <b>{pct(v)}</b></span>)}</div></article>):<div className="blank-state">No saved runs yet. Start with the AI Research Lab to train and compare models.</div>}</div><p className="muted-copy">{data?.note}</p></Panel></>}
function SystemPage({data}:{data:Payload|null}){return <><PageIntro eyebrow="RUNTIME HEALTH" title="A local, contained research stack" copy="The API reports its runtime mode and confirms that no outside market feed or brokerage connector is active."/><StatGrid items={[["Status",data?.status??'—'],["Python",data?.python??'—'],["Execution",data?.execution_mode??'—'],["Brokerage",data?.brokerage_connectors?'connected':'disabled']]}/><Panel eyebrow="BOUNDARIES" title="What this site does not do"><div className="steps-list">{['No broker account integration','No live market data connection','No real-money order execution','No claim that models reliably predict prices'].map((x,i)=><div className="step-link" key={x}><span>0{i+1}</span><div><b>{x}</b><small>Research and paper simulation only.</small></div></div>)}</div></Panel></>}
