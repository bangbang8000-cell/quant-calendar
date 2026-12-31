var Nt=(u,i)=>()=>(i||u((i={exports:{}}).exports,i),i.exports);var Ft=Nt((Rt,Pt)=>{(function(u,i){typeof Pt=="object"&&Pt.exports?Pt.exports=i():u.QuantPortfolioDerive=i()})(typeof self<"u"?self:void 0,function(){function u(s){var n=Number(s);return isFinite(n)?Math.round((n+(n>=0?1:-1)*1e-9)*100)/100:n}function i(s){if(s==null||s==="")return null;var n=Number(s);return isNaN(n)?null:n}function E(s,n){var d=Object.assign({},s);d._rt=!1;var z=i(s.close),v=i(s.pct_chg),H=!1;if(n){var N=i(n.price),F=i(n.change_pct);N!==null&&(z=N,H=!0),F!==null&&(v=F,H=!0)}if(z===null)return d.data_available=!1,d.close=null,d.pct_chg=null,d.market_value=null,d.float_profit=null,d.float_profit_pct=null,d.day_profit=null,d;var g=u(i(s.cost_price)||0),P=u(i(s.quantity)||0),k=u(z),w=v!==null?u(v):null;return d.cost_price=g,d.quantity=P,d.close=k,d.pct_chg=w,d.market_value=u(k*P),d.float_profit=u((k-g)*P),d.float_profit_pct=g?u((k-g)/g*100):null,d.day_profit=w!==null&&w!==-100?u(P*k*w/(100+w)):null,d.data_available=!0,d._rt=H,d}function O(s,n){var d=Array.isArray(s)?s:[],z=0;d.forEach(function(m){z+=(i(m.cost_price)||0)*(i(m.quantity)||0)});var v=Object.assign({},n||{});v.total_cost=u(z),v.total_market_value=null,v.float_profit=null,v.float_profit_pct=null,v.day_profit=null,v.day_profit_pct=null,v.cumulative_profit=null,v.data_available=!1,v.note="数据暂不可用",v._rt=!1;var H=d.filter(function(m){return m&&m.data_available});if(!H.length)return d.length||(v.note=""),v;var N=0,F=0,g=0,P=0,k=!1;H.forEach(function(m){N+=m.market_value,F+=m.cost_price*m.quantity,g+=m.float_profit,m.day_profit!==null&&m.day_profit!==void 0&&(P+=m.day_profit),m._rt&&(k=!0)});var w=N-P;return v.total_market_value=u(N),v.float_profit=u(g),v.float_profit_pct=F?u(g/F*100):null,v.day_profit=u(P),v.day_profit_pct=w?u(P/w*100):null,v.cumulative_profit=u(g),v.data_available=H.length===d.length,v.note=v.data_available?"":"部分数据暂不可用",v._rt=k,v}return{derivePosition:E,summarize:O,_round2:u}});(function(){window.__quantModules||(window.__quantModules={}),window.__quantModules.portfolio={create(u){const{ref:i,computed:E,watch:O}=Vue,s=i([]),n=i(null),d=i([]),z=()=>window.__quantModules&&window.__quantModules.realtimeQuotesStore||null,v=E(()=>{const t=window.QuantPortfolioDerive,e=z();return!t||!t.derivePosition?s.value:(s.value||[]).map(c=>t.derivePosition(c,e?e.quote(c.stock_code):null))}),H=E(()=>{const t=window.QuantPortfolioDerive,e=v.value;return!t||!t.summarize||!e||!e.length?n.value:t.summarize(e,n.value)}),N=E(()=>{const t=z(),e=s.value||[];if(!e.length||!t)return"";if(!e.some(l=>!!t.quote(l.stock_code)))return"快照行情";const p=t.status?t.status():{};if(!p.lastFrameAt)return"实时行情";const y=new Date(Number(p.lastFrameAt)+8*3600*1e3),D=l=>(l<10?"0":"")+l;return"实时行情 · 更新于 "+D(y.getUTCHours())+":"+D(y.getUTCMinutes())+":"+D(y.getUTCSeconds())});O(s,t=>{const e=z();e&&e.subscribe("portfolio",(t||[]).map(c=>c&&c.stock_code))},{immediate:!0});const F=i(!1),g=i(!1),P=i(!1),k=i(!1),w=i({stock_code:"",stock_name:"",cost_price:null,quantity:null}),m=i(!1),S=i(!1),R=i({stock_code:"",stock_name:"",action:"buy",price:null,quantity:null,trade_date:"",note:""}),b=i(!1),j=i("positions"),r=i(30),x=i(!1),M=i(""),B=i(!1),W=i({dates:[],equity:[],values:[]}),ot=E(()=>s.value.length),it=i("metrics"),$=i(!1),Y=i(""),J=i(!1),X=i({metrics:null,rules:[],rebalance:null}),nt=E(function(){const t=X.value.metrics;if(!t)return[];const e=function(p){return p==null?"--":Number(p).toFixed(2)+"%"},c=function(p){return p==null?"--":Number(p).toFixed(2)};return[{key:"volatility",label:"年化波动率",value:e(t.volatility)},{key:"var_historical",label:"VaR(95% 历史)",value:e(t.var_historical)},{key:"var_parametric",label:"VaR(95% 参数)",value:e(t.var_parametric)},{key:"cvar",label:"CVaR(95%)",value:e(t.cvar)},{key:"max_drawdown",label:"最大回撤",value:e(t.max_drawdown)},{key:"annual_return",label:"年化收益",value:e(t.annual_return)},{key:"sharpe_ratio",label:"夏普比率",value:c(t.sharpe_ratio)},{key:"sortino_ratio",label:"Sortino",value:c(t.sortino_ratio)},{key:"calmar_ratio",label:"Calmar",value:c(t.calmar_ratio)},{key:"beta",label:"Beta",value:c(t.beta)}]});async function ut(){$.value=!0;try{const t=await(await fetch("/api/portfolio/risk?days=60")).json(),e=await(await fetch("/api/portfolio/risk-rules?days=60")).json(),c=t&&t.success?t.risk:null,p=e&&e.success?e.rules||[]:[],y=e&&e.success?e.rebalance:null;X.value={metrics:c,rules:p,rebalance:y},J.value=!!(c&&Object.keys(c).length>0),Y.value=t&&t.note||e&&e.note||""}catch(t){console.warn("[portfolio] 加载风险数据失败:",t),J.value=!1,Y.value="风险数据加载失败"}finally{$.value=!1}}O(j,function(t){t==="risk"&&!J.value&&!$.value&&ut(),t==="trades"&&!F.value&&ct()});async function Z(){g.value=!0,P.value=!1;try{const e=await(await fetch("/api/portfolio")).json();e.success?(s.value=e.positions||[],n.value=e.summary||null):P.value=!0}catch(t){console.warn("[portfolio] 加载持仓失败:",t),P.value=!0}finally{g.value=!1}q()}async function kt(){const t=w.value,e=(t.stock_code||"").trim();if(!e){ElementPlus.ElMessage.warning("请输入股票代码");return}const c=Number(t.cost_price),p=Number(t.quantity);if(!(c>0)||!(p>0)){ElementPlus.ElMessage.warning("成本价与数量须为正数");return}m.value=!0;try{const D=await(await fetch("/api/portfolio/positions",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({stock_code:e,stock_name:(t.stock_name||"").trim(),cost_price:c,quantity:p})})).json();D.success?(ElementPlus.ElMessage.success(D.message||"持仓已更新"),k.value=!1,w.value={stock_code:"",stock_name:"",cost_price:null,quantity:null},await Z(),tt(r.value)):ElementPlus.ElMessage.error(D.message||"添加失败")}catch{ElementPlus.ElMessage.error("网络异常，添加失败")}finally{m.value=!1}}async function wt(t){try{await ElementPlus.ElMessageBox.confirm("确定删除持仓 "+t+" ？","删除持仓",{confirmButtonText:"删除",cancelButtonText:"取消",type:"warning"})}catch{return}try{const c=await(await fetch("/api/portfolio/positions/"+encodeURIComponent(t),{method:"DELETE"})).json();c.success?(ElementPlus.ElMessage.success("已删除持仓"),await Z(),ct(),tt(r.value)):ElementPlus.ElMessage.error(c.message||"删除失败")}catch{ElementPlus.ElMessage.error("网络异常，删除失败")}}function pt(t,e){R.value={stock_code:t,stock_name:e||"",action:"buy",price:null,quantity:null,trade_date:"",note:""},S.value=!0}async function ht(){const t=R.value;if(!t.stock_code){ElementPlus.ElMessage.warning("请选择持仓股票");return}const e=Number(t.price),c=Number(t.quantity);if(!(e>0)||!(c>0)){ElementPlus.ElMessage.warning("价格与数量须为正数");return}b.value=!0;try{const y=await(await fetch("/api/portfolio/trades",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({stock_code:t.stock_code,stock_name:t.stock_name||"",action:t.action,price:e,quantity:c,trade_date:t.trade_date||"",note:(t.note||"").trim()})})).json();y.success?(ElementPlus.ElMessage.success(y.message||"调仓已记录"),S.value=!1,await Z(),await ct(),tt(r.value)):ElementPlus.ElMessage.error(y.message||"记录失败")}catch{ElementPlus.ElMessage.error("网络异常，记录失败")}finally{b.value=!1}}async function ct(){try{const e=await(await fetch("/api/portfolio/trades")).json();e.success&&(d.value=e.trades||[],F.value=!0)}catch(t){console.warn("[portfolio] 加载调仓记录失败:",t)}}const A=t=>(getComputedStyle(document.documentElement).getPropertyValue(t)||"").trim();function _t(t){if(!t||!t.length)return[];let e=t[0]||0;const c=[];for(let p=0;p<t.length;p++){const y=t[p]||0;y>e&&(e=y),c.push(e>0?Math.round((y-e)/e*1e3)/10:0)}return c}function qt(){const t={primary:A("--qc-primary-600")||"#b8922a",textPrimary:A("--text-primary")||"#1f2937",textSecondary:A("--text-secondary")||"#6b7280",border:A("--border-light")||"#e5e7eb",up:A("--color-rise")||"#E63946",down:A("--color-fall")||"#2E7D32"},e=W.value;return{tooltip:{trigger:"axis",backgroundColor:A("--bg-card")||"#ffffff",borderColor:t.border,textStyle:{color:t.textPrimary},formatter:function(c){const p=c[0]?c[0].dataIndex:-1,y=e.dates[p]||"",D=e.equity[p],l=e.values[p];let f=y||"";return D!=null&&(f+="<br/>组合净值: "+D),l!=null&&(f+="<br/>组合市值: "+l),f}},grid:{left:48,right:48,top:20,bottom:30},xAxis:{type:"category",data:e.dates,boundaryGap:!1,axisLabel:{fontSize:10,color:t.textSecondary},axisLine:{lineStyle:{color:t.border}}},yAxis:[{type:"value",scale:!0,name:"净值",axisLabel:{fontSize:10,color:t.textSecondary},splitLine:{lineStyle:{color:t.border,type:"dashed"}}},{type:"value",name:"回撤%",axisLabel:{fontSize:10,color:t.down,formatter:"{value}%"},splitLine:{show:!1}}],series:[{name:"组合净值",type:"line",data:e.equity,smooth:!0,showSymbol:!1,lineStyle:{color:t.primary,width:2},itemStyle:{color:t.primary},areaStyle:{color:new echarts.graphic.LinearGradient(0,0,0,1,[{offset:0,color:A("--primary-rgb")?"rgba("+A("--primary-rgb")+",0.25)":"rgba(37,99,235,0.25)"},{offset:1,color:A("--primary-rgb")?"rgba("+A("--primary-rgb")+",0.02)":"rgba(37,99,235,0.02)"}])}},{name:"回撤",type:"line",yAxisIndex:1,data:_t(e.equity),smooth:!0,showSymbol:!1,lineStyle:{color:t.down,width:1.5},itemStyle:{color:t.down},areaStyle:{color:"rgba(46,125,50,0.15)"}}]}}function vt(){window.__quantModules&&window.__quantModules.charts&&window.__quantModules.charts.disposePortfolio&&window.__quantModules.charts.disposePortfolio("portfolioEquityChart")}function St(t,e,c){W.value={dates:t||[],equity:e||[],values:c||[]},B.value=!!t&&t.length>0,B.value&&window.__quantModules&&window.__quantModules.charts&&window.__quantModules.charts.renderPortfolioTo?window.__quantModules.charts.renderPortfolioTo("portfolioEquityChart",qt,{key:"portfolio-equity"}):vt()}async function tt(t){x.value=!0,M.value="";const e=Number(t)||r.value||30;r.value=e;try{const p=await(await fetch("/api/portfolio/equity_curve?days="+e)).json();p.success?(M.value=p.note||"",St(p.dates||[],p.equity||[],p.values||[])):(M.value="数据暂不可用",vt())}catch(c){console.warn("[portfolio] 加载收益曲线失败:",c),M.value="数据暂不可用",vt()}finally{x.value=!1}}const mt=i(!1),rt=i(!1),ft=i(!1),Q=i(null),G=i(""),L=i({total_capital:1e6,overwrite:!1}),xt=[2e5,5e5,1e6,2e6],K=i({to_add:[],only_in_portfolio:[],watchlist_count:0,position_count:0}),et=i(!1),yt=i(!1),U=i(!1);let a="";const o=E(function(){const t=n.value||{},e=Number(L.value.total_capital)||0,c=t.total_cost!=null?Number(t.total_cost):null;return{totalCapital:e,invested:c,cash:c!=null?Math.max(e-c,0):null,count:s.value.length,toAdd:(K.value.to_add||[]).length,onlyInPortfolio:(K.value.only_in_portfolio||[]).length}}),_=E(function(){return(K.value.to_add||[]).map(function(t){return t.stock_name||t.stock_code}).join("、")});async function q(){et.value=!0;try{const t=await(await fetch("/api/portfolio/network/diff")).json();t&&t.success&&(K.value={to_add:t.to_add||[],only_in_portfolio:t.only_in_portfolio||[],watchlist_count:t.watchlist_count||0,position_count:t.position_count||0},U.value=!!t.auto_sync,await I())}catch(t){console.warn("[portfolio] 加载组网差异失败:",t)}finally{et.value=!1}}async function I(){if(!U.value)return;const e=(K.value.to_add||[]).map(function(c){return c.stock_code}).slice().sort().join(",");!e||e===a||(a=e,await C(!0,!0))}async function V(t){U.value=!!t;try{await fetch("/api/portfolio/network/auto-sync",{method:"PUT",headers:{"Content-Type":"application/json"},body:JSON.stringify({auto_sync:U.value})})}catch{ElementPlus.ElMessage.error("自动同步开关保存失败"),U.value=!U.value;return}U.value?await I():ElementPlus.ElMessage.success("已关闭自动同步")}async function C(t,e){yt.value=!0;const c=JSON.stringify({total_capital:Number(L.value.total_capital)||0,mode:"equal"});try{const p=window.QuantWaitFeedback||{},y=await(await(typeof p.wrapFetch=="function"?p.wrapFetch("/api/portfolio/network/preview",{method:"POST",headers:{"Content-Type":"application/json"},body:c},"network/preview",{hasStale:!1,staleAsOf:""}):fetch("/api/portfolio/network/preview",{method:"POST",headers:{"Content-Type":"application/json"},body:c}))).json();if(!y||!y.success){ElementPlus.ElMessage.error(y&&(y.detail||y.message)||"组网预览失败");return}const D=y.plan||{};if(!D.position_count){window.__quantModules&&window.__quantModules.core?window.__quantModules.core.showToast("没有可建仓的标的，请调整总资金或自选","warning"):ElementPlus.ElMessage.warning("没有可建仓的标的，请调整总资金或自选");return}const l=y.diff&&y.diff.to_add?y.diff.to_add.length:0;if(!e){const h=t?"按总资金重新均分":"同步自选股",T="将按 "+at(D.total_capital)+" 元等权均分 "+D.position_count+" 只（自选新增 "+l+" 只），投入 "+at(D.invested)+" 元，留现金 "+at(D.cash_reserve)+" 元。已有持仓保留成本价，且不会删除任何持仓。";try{await ElementPlus.ElMessageBox.confirm(T,h,{confirmButtonText:"确认",cancelButtonText:"取消",type:"info"})}catch{return}}const f=await(await fetch("/api/portfolio/network/sync",{method:"POST",headers:{"Content-Type":"application/json"},body:c})).json();f&&f.success?(f.already_applied?ElementPlus.ElMessage.info(f.message||"该计划此前已同步"):ElementPlus.ElMessage.success(f.message||"持仓已同步"),await Z(),await q(),tt(r.value)):ElementPlus.ElMessage.error(f&&(f.detail||f.message)||"同步失败")}catch{ElementPlus.ElMessage.error("网络异常，同步失败")}finally{yt.value=!1}}const dt=E(function(){const t=Q.value;return t?{total:t.total_capital,invested:t.invested,cash:t.cash_reserve,cashPct:t.cash_reserve_pct,count:t.position_count,skipped:(t.skipped||[]).length,warnings:t.warnings||[]}:null});function at(t){return t==null||isNaN(Number(t))?"--":Number(t).toLocaleString("zh-CN",{minimumFractionDigits:2,maximumFractionDigits:2})}function Tt(t){L.value.total_capital=t,Ct()}async function zt(){mt.value=!0,Q.value=null,G.value="",await Ct()}async function Ct(){rt.value=!0,G.value="";try{const t=await fetch("/api/portfolio/plans/preview",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({total_capital:Number(L.value.total_capital)||0,mode:"equal"})}),e=await t.json();t.ok&&e.success?(Q.value=e.plan||null,G.value=e.note||""):(Q.value=null,G.value=e&&(e.detail||e.message)||"预览失败")}catch(t){console.warn("[portfolio] 建仓预览失败:",t),Q.value=null,G.value="网络异常，预览失败"}finally{rt.value=!1}}async function Mt(){const t=Q.value;if(!t||!t.position_count){window.__quantModules&&window.__quantModules.core?window.__quantModules.core.showToast("没有可建仓的标的，请调整总资金后重新预览","warning"):ElementPlus.ElMessage.warning("没有可建仓的标的，请调整总资金后重新预览");return}if(L.value.overwrite)try{await ElementPlus.ElMessageBox.confirm("将清空当前组合的全部持仓后按本次计划重建，是否继续？","覆盖建仓",{confirmButtonText:"覆盖建仓",cancelButtonText:"取消",type:"warning"})}catch{return}ft.value=!0;try{const e=await fetch("/api/portfolio/plans",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({total_capital:Number(L.value.total_capital)||0,mode:"equal",overwrite:!!L.value.overwrite})}),c=await e.json();e.ok&&c.success?(c.already_applied?ElementPlus.ElMessage.warning(c.message||"该计划此前已建仓"):ElementPlus.ElMessage.success(c.message||"已按计划建仓"),mt.value=!1,await Z(),tt(r.value)):ElementPlus.ElMessage.error(c&&(c.detail||c.message)||"建仓失败")}catch{ElementPlus.ElMessage.error("网络异常，建仓失败")}finally{ft.value=!1}}window.__quantModules&&window.__quantModules.echartsTheme&&!window.__quantModules.echartsTheme.__portfolioChartRegistered&&(window.__quantModules.echartsTheme.__portfolioChartRegistered=!0,window.__quantModules.echartsTheme.registerChart(function(){window.__quantModules&&window.__quantModules.charts&&window.__quantModules.charts.redrawPortfolio&&window.__quantModules.charts.redrawPortfolio("portfolioEquityChart")}));function Dt(t,e){if(t==null||t===""||isNaN(Number(t)))return"--";const c=Number(t),p=e??2;return(c>=0?"+":"")+c.toFixed(p)}function Et(t,e){if(t==null||t===""||isNaN(Number(t)))return"--";const c=Number(t),p=e??2;return(c>=0?"+":"")+c.toFixed(p)+"%"}function gt(t){if(t==null||t===""||isNaN(Number(t)))return"";const e=Number(t);return e>0?"portfolio-up":e<0?"portfolio-down":""}return{positions:v,summary:H,portfolioRtHint:N,trades:d,loading:g,loadError:P,showAddForm:k,addForm:w,addSaving:m,tradeFormVisible:S,tradeForm:R,tradeSaving:b,portfolioTab:j,equityDays:r,equityLoading:x,equityNote:M,equityHasData:B,portfolioCount:ot,loadPortfolio:Z,addPosition:kt,removePosition:wt,openTradeForm:pt,submitTrade:ht,loadTrades:ct,loadEquity:tt,fmtSigned:Dt,fmtSignedPct:Et,signClass:gt,riskTab:it,riskLoading:$,riskNote:Y,riskHasData:J,riskData:X,riskMetricList:nt,loadRisk:ut,planVisible:mt,planLoading:rt,planApplying:ft,planPreview:Q,planNote:G,planForm:L,PLAN_QUICK_CAPITAL:xt,planTotals:dt,money:at,setPlanCapital:Tt,openPlanDialog:zt,previewPlan:Ct,applyPlan:Mt,networkDiff:K,networkLoading:et,networkSyncing:yt,autoSync:U,networkSummary:o,networkAddNames:_,loadNetworkDiff:q,syncNetwork:C,setAutoSync:V}}}})();window.__quantModules=window.__quantModules||{};window.__quantModules.aiPage=window.__quantModules.aiPage||{};window.__quantModules.aiPage.part1=`
                <div v-if="currentPage === 'ai'" key="ai">
                    <!-- V6.1 (PRD-6.1 F3): 移除页内标题 (由中栏/面包屑承载) -->

                    <!-- overview: 概览统计 + 快捷操作 -->
                    <div v-if="currentSubPage === 'overview'">
                        <!-- 6.4.1 (FR-642b): 结论页陈旧护栏 — 仅陈旧时渲染 -->
                        <qc-page-stale-bar></qc-page-stale-bar>
                        <div class="flex-end-gap-8-mb16">
                            <el-button size="small" @click="showBatchEvaluate = true">
                                {{ t('ai.batchEval') }}
                            </el-button>
                            <el-button size="small" @click="showAutoEvaluateSettings = true">
                                <span class="mr-4"><qc-icon name="settings" :size="14" /></span>{{ t('ai.autoEval') }}
                            </el-button>
                        </div>

                        <!-- 统计卡片 -->
                        <div class="dashboard-grid mb-20">
                            <qc-stat-card @click="currentSubPage = 'history'" tabindex="0" role="button" aria-label="历史评估" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)" tone="primary" icon="file-text" :value="aiHistory.length" :label="t('ai.totalEval')"></qc-stat-card>
                            <qc-stat-card @click="currentSubPage = 'history'" tabindex="0" role="button" aria-label="覆盖股票" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)" tone="success" icon="trending-up" :value="aiHistoryStockCount" :label="t('ai.coveredStocks')"></qc-stat-card>
                            <qc-stat-card @click="currentSubPage = 'watchlist'" tabindex="0" role="button" aria-label="自选股" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)" tone="gold" icon="star" :value="watchlist.length" :label="t('ai.watchlist')"></qc-stat-card>
                            <!-- v3.17.8 (FR-3.17.5): 组合持仓入口 -->
                            <qc-stat-card @click="currentSubPage = 'portfolio'" tabindex="0" role="button" aria-label="组合持仓" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)" tone="gold" icon="wallet" :value="positions.length" :label="t('ai.portfolio')"></qc-stat-card>
                            <!-- v5.4.0 (FR-5.4.4): 重点跟踪入口 -->
                            <qc-stat-card v-if="showAllAiStats" @click="currentSubPage = 'focus'" tabindex="0" role="button" aria-label="重点跟踪" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)" tone="info" icon="target" value="5 档" label="重点跟踪"></qc-stat-card>
                            <!-- V6.6: 启用/暂停 — 图标随状态切换，语义色走 tone=warning -->
                            <qc-stat-card v-if="showAllAiStats" @click="showAutoEvaluateSettings = true" tabindex="0" role="button" aria-label="自动评估设置" @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)" :style="{opacity: autoEvaluateConfig.enabled ? 1 : 0.6}" tone="warning" :icon="autoEvaluateConfig.enabled ? 'play' : 'pause'" :value="autoEvaluateConfig.enabled ? t('ai.running') : t('ai.paused')" :label="t('ai.autoEval')"></qc-stat-card>
                            <!-- v3.5.0-T6: AI 用量统计 -->
                            <!-- v3.17.6: title 提示详细用量位置 (系统→用量统计) -->
                            <qc-stat-card v-if="showAllAiStats" title="AI 模型调用统计, 模型分布/近30天趋势见 系统→用量统计" tone="info" icon="zap" :value="aiUsage.total_calls || 0" :label="t('ai.aiCalls')"></qc-stat-card>
                        </div>
                        <div class="ai-more-toggle ai-more-stats">
                            <el-button size="small" text @click="showAllAiStats = !showAllAiStats">
                                {{ showAllAiStats ? '收起指标' : '更多指标' }}
                            </el-button>
                        </div>

                        <!-- v3.5.0-T5: 策略推荐 -->
                        <div class="card mb-4" v-if="strategyRecommendations.length">
                            <div class="card-title">{{ t('ai.strategyRecommend') }} <span class="text-sm-tertiary-normal">基于你的 {{ strategyRecommendations.length > 0 ? watchlist.length : 0 }} 只自选股风格</span></div>
                            <div class="grid-auto-fit-240">
                                <div class="rec-card" v-for="r in strategyRecommendations" :key="r.strategy_id">
                                    <div class="flex-between-mb6">
                                        <span class="text-semibold">{{ r.name }}</span>
                                        <span class="text-sm-primary-semibold">{{ fmtPct(r.score) }}</span>
                                    </div>
                                    <div class="rec-card-reason">{{ r.reason || r.desc || '与你的自选股风格匹配' }}</div>
                                    <el-button size="small" text type="primary" @click="applyRecommendation(r)">用此策略评估</el-button>
                                </div>
                            </div>
                        </div>

                        <!-- 最近评估 -->
                        <div class="card mb-4" v-if="aiHistory.length> 0">
                            <div class="card-title flex-between">
                                <span>{{ t('ai.recentEval') }}</span>
                                <el-button size="small" text @click="currentSubPage = 'history'">{{ t('ai.viewAll') }}</el-button>
                            </div>
                            <div class="hscroll-gap-12">
                                <div v-for="item in aiHistory.slice(0,3)" :key="item.id" @click="viewAiResult(item)" class="hover-lift recent-card">
                                    <div class="flex-between-mb8">
                                        <span class="text-md-semibold">{{ item.stock_code }}</span>
                                        <!-- V6.6: item.result.level_color 服务端返回实时色，保留内联 -->
                                        <span :style="{color: levelColor(item.result.level),fontWeight:'var(--font-bold)',fontSize:'var(--qc-font-size-lg)'}">{{ fmtNum(item.result.total_score) }}</span>
                                    </div>
                                    <div class="text-sm-secondary-mb6">{{ item.stock_name }}</div>
                                    <div class="flex-between">
                                        <!-- V6.6: level_color 服务端实时色（含 20 透明底），保留内联 -->
                                        <span :style="{background: levelBg(item.result.level),color: levelColor(item.result.level),padding:'2px 8px',borderRadius:'10px',fontSize:'var(--font-xs)'}">{{ item.result.level }}</span>
                                        <span class="text-xs-tertiary">{{ (item.evaluate_time||'').split('T')[0] }}</span>
                                    </div>
                                    <!-- V5.3.0 (T-5.3.5.1): 归因徽标 — 机会/风险因子计数 + 一致性提示 -->
                                    <div v-if="item.attribution && item.attribution.available" class="flex-gap-8-c mt-4">
                                        <span v-if="(item.attribution.hits||[]).filter(h=>h.signal==='opportunity').length" class="text-xs" style="color:var(--market-up-text)">{{ (item.attribution.hits||[]).filter(h=>h.signal==='opportunity').length }} 机</span>
                                        <span v-if="(item.attribution.misses||[]).filter(m=>m.signal==='risk').length" class="text-xs" style="color:var(--market-down-text)">{{ (item.attribution.misses||[]).filter(m=>m.signal==='risk').length }} 险</span>
                                        <span class="text-xs-tertiary" v-if="item.attribution.consistency_note">{{ item.attribution.consistency_note }}</span>
                                    </div>
                                    <div v-else-if="item.attribution && !item.attribution.available" class="text-xs-tertiary mt-4">归因数据不足 <qc-icon name="alert-triangle" :size="14" /></div>
                                </div>
                            </div>
                        </div>

                        <!-- 评分分布 + 快捷操作 双栏 -->
                        <div class="grid-2col-gap16-mb16">
                            <!-- 评分分布 -->
                            <div class="card" v-if="aiHistory.length > 0">
                                <div class="card-title">{{ t('ai.scoreDist') }}</div>
                                <div class="flex-c-gap-8-mb6" v-for="bar in scoreDistribution" :key="bar.label">
                                    <span class="bar-label">{{ bar.label }}</span>
                                    <div class="bar-track">
                                        <!-- v7.36 (R3 / PAG-06): 中性柱 + 低分红色描边 -->
                                        <div class="score-bar" :class="{ 'is-low': bar.tone === 'low' }"
                                             :style="{width:bar.pct+'%',minWidth:bar.count>0?'4px':'0'}"></div>
                                    </div>
                                    <span class="bar-count">{{ bar.count }}</span>
                                </div>
                            </div>
                            <!-- 快捷操作 -->
                            <div class="card">
                                <div class="card-title">{{ t('ai.quickOps') }}</div>
                                <div class="flex-col-gap-10">
                                    <div class="text-sm-secondary-mb4" v-if="watchlist.length> 0">{{ t('ai.chooseFromWatchlist') }}</div>
                                    <el-select class="w-select-sm" v-if="watchlist.length> 0" v-model="quickEvalStock" :placeholder="t('ai.chooseFromWatchlist')" size="small" clearable>
                                        <el-option v-for="s in watchlist" :key="s.code" :label="s.code + ' ' + s.name" :value="s.code" />
                                    </el-select>
                                    <div class="flex-gap-8-c" v-if="watchlist.length> 0">
                                        <span class="text-xs-tertiary-nowrap">{{ t('ai.strategyLabel') }}</span>
                                        <el-radio-group v-model="evalStrategy" size="small">
                                            <el-radio-button value="default">综合</el-radio-button>
                                            <el-radio-button value="trend">趋势</el-radio-button>
                                            <el-radio-button value="value">价值</el-radio-button>
                                            <el-radio-button value="short_term">短线</el-radio-button>
                                        </el-radio-group>
                                    </div>
                                    <el-button class="align-self-start" v-if="watchlist.length> 0" type="primary" size="small" @click="quickEvaluate" :disabled="!quickEvalStock" :loading="aiLoading">{{ t('ai.quickEval') }}</el-button>
                                    <div class="text-center-tertiary-pad20x0" v-if="watchlist.length === 0">
                                        <div class="text-3xl-mb8"><qc-icon name="star" :size="36" /></div>
                                        <div class="text-sm">{{ t('ai.noWatchlist') }}</div>
                                        <el-button class="mt-2" size="small" @click="currentSubPage = 'watchlist'">{{ t('ai.goAddWatchlist') }}</el-button>
                                    </div>
                                    <div class="section-top-thin">
                                        <el-button class="w-100" size="small" @click="showBatchEvaluate = true">{{ t('ai.batchEvalInput') }}</el-button>
                                    </div>
                                </div>
                            </div>
                        </div>

                        <!-- 6.3.1 (T-6.3.1.3): 概览取数失败错误态（可重试） -->
                        <qc-state-panel v-if="aiHistoryError && aiHistory.length === 0" type="error" @retry="loadAiHistory"></qc-state-panel>
                        <!-- 空状态：无任何评估记录 -->
                        <div v-else-if="aiHistory.length === 0" class="card text-center-pad40x20">
                            <div class="empty-state-icon-md"><qc-icon name="bot" :size="32" /></div>
                            <div class="text-lg-semibold-primary-mb8">{{ t('ai.title') }}</div>
                            <div class="text-md-secondary-mb20">{{ t('ai.subtitle') }}</div>
                            <div class="flex-gap-12-center">
                                <el-button type="primary" @click="currentSubPage = 'watchlist'">{{ t('ai.manageWatchlist') }}</el-button>
                                <el-button @click="showBatchEvaluate = true">{{ t('ai.batchEval') }}</el-button>
                            </div>
                        </div>
                    </div>

                    <!-- history: 评估历史记录 -->
                    <div v-else-if="currentSubPage === 'evaluation-analysis'">
                        <!-- v3.17.6 (FR-3.17.6): 评估命中率（决策复盘） -->
                        <div class="card eval-track-card">
                            <div class="card-title">{{ t('ai.evalHitRate') }} <span class="eval-track-title-hint">对照评估后 5/10/20 个交易日实际涨跌</span></div>
                            <!-- V5.3.0 (T-5.3.1.2): 收敛为统一状态面板 -->
                            <qc-state-panel v-if="trackLoading" type="loading"></qc-state-panel>
                            <qc-state-panel v-else-if="trackError" type="error" @retry="loadTrack"></qc-state-panel>
                            <qc-state-panel v-else-if="!trackData || !trackData.samples || trackData.samples.length === 0" type="empty" icon="bar-chart-3" :title="t('ai.insufficientSamples')" action-text="去看评估历史" action-key="go_eval_history"></qc-state-panel>
                            <template v-else>
                                <div class="eval-track-overall">
                                    <div v-for="w in trackWindows" :key="w.key" class="eval-track-stat">
                                        <div class="eval-track-stat-value">{{ fmtTrackRate(trackData.overall[w.key]) }}</div>
                                        <div class="eval-track-stat-label">{{ w.label }}命中率（{{ trackData.overall[w.key].total }} 样本）</div>
                                    </div>
                                </div>
                                <div class="eval-track-note">{{ trackData.note }}</div>
                                <div class="eval-track-grid">
                                    <div>
                                        <div class="eval-track-subtitle">{{ t('ai.hitRateByModel') }}</div>
                                        <table class="eval-track-table">
                                            <thead>
                                                <tr><th>模型</th><th>5日</th><th>10日</th><th>20日</th><th>样本</th></tr>
                                            </thead>
                                            <tbody>
                                                <tr v-for="(st, name) in trackData.by_model" :key="name">
                                                    <td>{{ name }}</td>
                                                    <td>{{ fmtTrackRate(st.n5) }}</td>
                                                    <td>{{ fmtTrackRate(st.n10) }}</td>
                                                    <td>{{ fmtTrackRate(st.n20) }}</td>
                                                    <td>{{ st.n5.total }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                    <div>
                                        <div class="eval-track-subtitle">{{ t('ai.hitRateByLevel') }}</div>
                                        <table class="eval-track-table">
                                            <thead>
                                                <tr><th>评级</th><th>5日</th><th>10日</th><th>20日</th><th>样本</th></tr>
                                            </thead>
                                            <tbody>
                                                <tr v-for="(st, name) in trackData.by_level" :key="name">
                                                    <td>{{ name }}</td>
                                                    <td>{{ fmtTrackRate(st.n5) }}</td>
                                                    <td>{{ fmtTrackRate(st.n10) }}</td>
                                                    <td>{{ fmtTrackRate(st.n20) }}</td>
                                                    <td>{{ st.n5.total }}</td>
                                                </tr>
                                            </tbody>
                                        </table>
                                    </div>
                                </div>
                                <!-- v3.18 (FR-3.18.6): 决策复盘 — 按日期浏览 (by_date 命中标注) -->
                                <div class="eval-track-subtitle">按日期浏览（{{ trackWindow }} 日窗口命中标注）</div>
                                <div class="flex-gap-4">
                                    <el-button size="small" :type="trackWindow === 5 ? 'primary' : ''" @click="setTrackWindow(5)">5日</el-button>
                                    <el-button size="small" :type="trackWindow === 10 ? 'primary' : ''" @click="setTrackWindow(10)">10日</el-button>
                                    <el-button size="small" :type="trackWindow === 20 ? 'primary' : ''" @click="setTrackWindow(20)">20日</el-button>
                                </div>
                                <div v-for="(samples, date) in trackData.by_date" :key="date">
                                    <div class="eval-track-subtitle">{{ date }}（{{ samples.length }} 条）</div>
                                    <table class="eval-track-table">
                                        <thead>
                                            <tr><th>股票</th><th>评级</th><th>模型</th><th>{{ trackWindow }}日命中</th></tr>
                                        </thead>
                                        <tbody>
                                            <tr v-for="s in samples" :key="s.id">
                                                <td>{{ s.stock_name || s.stock_code }}</td>
                                                <td>{{ s.level }}</td>
                                                <td>{{ s.provider }}</td>
                                                <td>{{ trackHitText(s, trackWindow) }}</td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </template>
                        </div>
                    </div>

                    <div v-else-if="currentSubPage === 'history'">

                        <!-- 批量操作工具栏 -->
                        <div class="card mb-4">
                            <div class="flex-between">
                                <div class="color-secondary">
                                    <span v-if="selectedHistoryIds.length > 0">已选择 <strong class="color-primary">{{ selectedHistoryIds.length }}</strong> 条记录</span>
                                    <span v-else>可选多条记录进行批量操作</span>
                                </div>
                                <div class="flex-gap-8">
                                    <el-button size="small" @click="selectAllHistory">{{ selectedHistoryIds.length === aiHistory.length ? '取消全选' : '全选' }}</el-button>
                                    <el-button v-if="selectedHistoryIds.length > 0" size="small" @click="batchReevaluateHistory"><qc-icon name="refresh" :size="14" /> 再次评估</el-button>
                                    <el-button v-if="selectedHistoryIds.length > 0" size="small" type="success" @click="batchAddToWatchlist"><qc-icon name="star" :size="14" /> 加入自选</el-button>
                                    <el-button v-if="selectedHistoryIds.length > 0" size="small" type="warning" @click="batchAddToPortfolio"><qc-icon name="bar-chart-3" :size="14" /> 加入组合</el-button>
                                    <el-button v-if="selectedHistoryIds.length > 0" size="small" type="danger" @click="deleteSelectedHistory"><qc-icon name="trash-2" :size="14" /> 批量删除</el-button>
                                    <el-button v-if="selectedHistoryIds.length > 0" size="small" @click="clearSelection">取消选择</el-button>
                                </div>
                            </div>
                        </div>

                        <div class="card">
                            <div class="card-title">{{ t('ai.historyTitle') }} <span class="card-title-hint">共 {{ Object.keys(groupedByDate).length }} 天 · {{ aiHistory.length }} 条</span></div>
                        <!-- v3.16 (16.7): 统一加载/离线/错误态（可重试） -->
                        <qc-state-panel v-if="aiHistoryLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="!isOnline" type="offline" @retry="loadAiHistory"></qc-state-panel>
                        <qc-state-panel v-else-if="aiHistoryError" type="error" @retry="loadAiHistory"></qc-state-panel>
                        <qc-state-panel v-else-if="aiHistory.length === 0" type="empty" icon="bot" :title="t('ai.noEvalRecord')" :desc="t('ai.evalHint')" action-text="去量化日历选股" action-key="go_pool"></qc-state-panel>

                        <!-- V5.20 (F1): 中栏分组列表 + 右栏详情工作区 (弹窗模式时仅列表全宽, 面板不渲染) -->
                        <qc-detail-split :enabled="detailSplitEnabled">
                        <template #list>
                        <!-- 视图切换 -->
                        <div class="flex-gap-8-mb12" v-if="aiHistory.length> 0">
                            <el-button size="small" @click="aiHistoryView = 'date'" :type="aiHistoryView === 'date' ? 'primary' : ''">{{ t('ai.byDate') }}</el-button>
                            <el-button size="small" @click="aiHistoryView = 'month'" :type="aiHistoryView === 'month' ? 'primary' : ''">{{ t('ai.byMonth') }}</el-button>
                            <el-button size="small" @click="aiHistoryView = 'stock'" :type="aiHistoryView === 'stock' ? 'primary' : ''">{{ t('ai.byStock') }}</el-button>
                        </div>

                        <!-- 按日期聚合展示 -->
                        <div v-if="aiHistoryView === 'date'" class="ai-history-list">
                            <template v-for="(records, date) in groupedByDate" :key="date">
                                <div class="date-group-card" :style="{marginBottom: '8px'}">
                                    <div class="date-group-header">
                                        <!-- 日期级复选框 -->
                                        <div @click.stop="toggleSelectDate(date)" class="history-checkbox flex-vcenter">
                                            <div class="checkbox-inner" :class="{'checked': records.every(r => selectedHistoryIds.includes(r.id))}" :style="records.some(r => selectedHistoryIds.includes(r.id)) && !records.every(r => selectedHistoryIds.includes(r.id)) ? {background: 'var(--primary-color)', borderColor: 'var(--primary-color)', opacity: '0.5'} : {}">
                                                {{ records.every(r => selectedHistoryIds.includes(r.id)) ? '✓' : (records.some(r => selectedHistoryIds.includes(r.id)) ? '−' : '') }}
                                            </div>
                                        </div>
                                        <div class="flex-1" @click="toggleDateExpand(date)">
                                            <div class="flex-c-gap-8">
                                                <span class="text-md-semibold"><qc-icon name="calendar" :size="14" /> {{ date }}</span>
                                                <span class="count-badge-sm">{{ records.length }}条评估</span>
                                            </div>
                                        </div>
                                        <div class="group-toggle-arrow" @click="toggleDateExpand(date)" :style="{transform: expandedDates.includes(date) ? 'rotate(90deg)' : ''}">▶</div>
                                    </div>
                                    <div v-if="expandedDates.includes(date)" class="date-group-records records-indent">
                                        <!-- v3.16 (16.7): 内层虚拟滚动（分组较大时仅渲染可视区记录） -->
                                        <!-- v3.16 (16.9): 行模板收敛至 qc-history-record -->
                                        <qc-virtual-list class="vlist-max-h-420" :items="records" :row-height="96">
                                            <template #default="{ item: record }">
                                            <qc-history-record :item="record" type="history" :show-dims="true" time-format="time"></qc-history-record>
                                            </template>
                                        </qc-virtual-list>
                                    </div>
                                </div>
                            </template>
                        </div>

                        <!-- 按月聚合展示 -->
                        <div v-else-if="aiHistoryView === 'month'" class="ai-history-list">
                            <template v-for="(records, month) in groupedByMonth" :key="month">
                                <div class="date-group-card" :style="{marginBottom: '8px'}">
                                    <div class="date-group-header">
                                        <div @click.stop="toggleSelectMonth(month)" class="history-checkbox flex-vcenter">
                                            <div class="checkbox-inner" :class="{'checked': records.every(r => selectedHistoryIds.includes(r.id))}" :style="records.some(r => selectedHistoryIds.includes(r.id)) && !records.every(r => selectedHistoryIds.includes(r.id)) ? {background: 'var(--primary-color)', borderColor: 'var(--primary-color)', opacity: '0.5'} : {}">
                                                {{ records.every(r => selectedHistoryIds.includes(r.id)) ? '✓' : (records.some(r => selectedHistoryIds.includes(r.id)) ? '−' : '') }}
                                            </div>
                                        </div>
                                        <div class="flex-1" @click="toggleMonthExpand(month)">
                                            <div class="flex-c-gap-8">
                                                <span class="text-md-semibold"><qc-icon name="calendar-days" :size="14" /> {{ month }}</span>
                                                <span class="count-badge-sm">{{ records.length }}条评估</span>
                                            </div>
                                        </div>
                                        <div class="group-toggle-arrow" @click="toggleMonthExpand(month)" :style="{transform: expandedMonths.includes(month) ? 'rotate(90deg)' : ''}">▶</div>
                                    </div>
                                    <div v-if="expandedMonths.includes(month)" class="date-group-records records-indent">
                                        <!-- v3.16 (16.7): 内层虚拟滚动 -->
                                        <!-- v3.16 (16.9): 行模板收敛至 qc-history-record -->
                                        <qc-virtual-list class="vlist-max-h-420" :items="records" :row-height="96">
                                            <template #default="{ item: record }">
                                            <qc-history-record :item="record" type="history" time-format="datetime"></qc-history-record>
                                            </template>
                                        </qc-virtual-list>
                                    </div>
                                </div>
                            </template>
                        </div>

                        <!-- 按股票聚合展示 -->
                        <div v-else class="ai-history-list">
                            <div class="group-border-card" v-for="(records, code) in aiHistoryByStock" :key="code">
                                <div class="date-group-header">
                                        <!-- 股票级复选框 -->
                                        <div @click.stop="toggleSelectStock(code)" class="history-checkbox flex-vcenter">
                                            <div class="checkbox-inner" :class="{'checked': records.every(r => selectedHistoryIds.includes(r.id))}" :style="records.some(r => selectedHistoryIds.includes(r.id)) && !records.every(r => selectedHistoryIds.includes(r.id)) ? {background: 'var(--primary-color)', borderColor: 'var(--primary-color)', opacity: '0.5'} : {}">
                                                {{ records.every(r => selectedHistoryIds.includes(r.id)) ? '✓' : (records.some(r => selectedHistoryIds.includes(r.id)) ? '−' : '') }}
                                            </div>
                                        </div>
                                        <div class="group-title-click" @click="toggleStockExpand(code)">
                                        <div class="flex-c-gap-8">
                                            <strong>{{ code }}</strong>
                                            <span class="color-tertiary">{{ records[0].stock_name }}</span>
                                            <span class="count-badge-sm">{{ records.length }}次</span>
                                            <!-- V6.6: records[0].result.level_color 服务端实时色，保留内联 -->
                                            <span :style="{color: levelColor(records[0].result.level), fontSize: 'var(--font-sm)'}">最新{{ fmtNum(records[0].result.total_score) }}分</span>
                                        </div>
                                    </div>
                                    <span class="group-toggle-arrow" :style="{transform: expandedStocks.includes(code) ? 'rotate(90deg)' : ''}">▶</span>
                                </div>
                                <div class="records-indent-sm" v-if="expandedStocks.includes(code)">
                                    <!-- v3.7.14: 评估历史趋势图 -->
                                    <div class="trend-chart-box" v-if="records.length> 1" :ref="el => registerTrendChart(el, code, records)"></div>
                                    <!-- v3.16 (16.7): 内层虚拟滚动（单股多次评估时仅渲染可视区） -->
                                    <!-- v3.16 (16.9): 行模板收敛至 qc-history-record -->
                                    <qc-virtual-list class="vlist-max-h-420" :items="records" :row-height="96">
                                        <template #default="{ item: record }">
                                    <qc-history-record :item="record" type="history" time-format="time"></qc-history-record>
                                        </template>
                                    </qc-virtual-list>
                                </div>
                            </div>
                        </div>

                        <!-- v3.17.9 (FR-3.17.9): 评估历史懒加载 — 滚动触底 + 手动按钮加载更多 -->
                        <div v-if="aiHistory.length > 0 && hasMoreAiHistory" class="ai-history-loadmore">
                            <el-button size="small" :loading="aiHistoryLoadingMore" @click="loadMoreAiHistory">
                                加载更多（剩余 {{ aiHistoryTotal - aiHistory.length }} 条）
                            </el-button>
                        </div>
                        </template>
                        <template #pane>
                            <qc-stock-detail-dialog :embedded="true"></qc-stock-detail-dialog>
                        </template>
                        </qc-detail-split>
                    </div>
                    </div>

                    <!-- chat_history: 问股历史 (v2.4) -->
                    <div v-else-if="currentSubPage === 'chat_history'">
                        <!-- 批量操作工具栏 -->
                        <div class="card mb-4">
                            <div class="flex-between">
                                <div class="color-secondary">
                                    <span v-if="selectedChatIds.length > 0">已选择 <strong class="color-primary">{{ selectedChatIds.length }}</strong> 条对话</span>
                                    <span v-else>可选多条记录进行批量操作</span>
                                </div>
                                <div class="flex-gap-8">
                                    <el-button size="small" @click="selectAllChatSessions">{{ selectedChatIds.length === allChatSessionsFlat.length ? '取消全选' : '全选' }}</el-button>
                                    <el-button v-if="selectedChatIds.length > 0" size="small" type="danger" @click="deleteSelectedChatSessions"><qc-icon name="trash-2" :size="14" /> 批量删除</el-button>
                                    <el-button v-if="selectedChatIds.length > 0" size="small" @click="selectedChatIds = []">取消选择</el-button>
                                </div>
                            </div>
                        </div>

                        <div class="card">
                            <div class="card-title"><qc-icon name="message-circle" :size="16" /> AI 问股历史 <span class="card-title-hint">共 {{ Object.keys(chatGroupedByDate).length }} 天 · {{ allChatSessionsFlat.length }} 条</span>
                                <el-button v-if="chatHistoryScope === 'all'" size="small" text @click="loadChatHistory('mine')">返回我的记录</el-button>
                                <el-button v-else-if="chatHistoryMeta && chatHistoryMeta.other_total > 0" size="small" text @click="loadChatHistory('all')">查看其他账号记录（{{ chatHistoryMeta.other_total }} 条）</el-button>
                            </div>
                        <!-- v3.16 (16.7): 统一加载/离线/错误态（可重试） -->
                        <qc-state-panel v-if="chatHistoryLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="!isOnline" type="offline" @retry="loadChatHistory"></qc-state-panel>
                        <qc-state-panel v-else-if="chatHistoryError" type="error" @retry="loadChatHistory"></qc-state-panel>
                        <!-- v7.19 (FR-7): 空态分级 —— 「当前账号无记录」与「系统无数据」是两件事 -->
                        <qc-state-panel v-else-if="allChatSessionsFlat.length === 0" type="empty" icon="message-circle"
                            :title="(chatHistoryMeta && chatHistoryMeta.other_total > 0) ? '当前账号暂无问股记录' : '暂无问股记录'"
                            :desc="(chatHistoryMeta && chatHistoryMeta.other_total > 0) ? ('系统另有 ' + chatHistoryMeta.other_total + ' 条记录属于其他账号，按账号隔离不可见；点击查看全部记录（只读）') : '在股票详情页点击「AI 问股」开始对话'"
                            action-text="开始新对话" action-key="new_chat" @action="onChatHistoryEmptyAction"></qc-state-panel>

                        <!-- V5.20 (F1): 中栏分组列表 + 右栏详情工作区 (弹窗模式时仅列表全宽, 面板不渲染) -->
`;window.__quantModules=window.__quantModules||{};window.__quantModules.aiPage=window.__quantModules.aiPage||{};window.__quantModules.aiPage.part2=`                        <qc-detail-split :enabled="detailSplitEnabled">
                        <template #list>
                        <!-- 视图切换 -->
                        <div class="flex-gap-8-mb12" v-if="allChatSessionsFlat.length> 0">
                            <el-button size="small" @click="chatHistoryView = 'date'" :type="chatHistoryView === 'date' ? 'primary' : ''"><qc-icon name="calendar" :size="14" /> 按日期</el-button>
                            <el-button size="small" @click="chatHistoryView = 'month'" :type="chatHistoryView === 'month' ? 'primary' : ''"><qc-icon name="calendar-days" :size="14" /> 按月</el-button>
                            <el-button size="small" @click="chatHistoryView = 'stock'" :type="chatHistoryView === 'stock' ? 'primary' : ''"><qc-icon name="trending-up" :size="14" /> 按股票</el-button>
                        </div>

                        <!-- 按日期聚合 -->
                        <div v-if="chatHistoryView === 'date' && allChatSessionsFlat.length > 0" class="ai-history-list">
                            <template v-for="(sessions, date) in chatGroupedByDate" :key="date">
                                <div class="date-group-card" :style="{marginBottom: '8px'}">
                                    <div class="date-group-header">
                                        <div @click.stop="toggleSelectChatDate(date)" class="history-checkbox flex-vcenter">
                                            <div class="checkbox-inner" :class="{'checked': sessions.every(s => selectedChatIds.includes(s.id))}" :style="sessions.some(s => selectedChatIds.includes(s.id)) && !sessions.every(s => selectedChatIds.includes(s.id)) ? {background: 'var(--primary-color)', borderColor: 'var(--primary-color)', opacity: '0.5'} : {}">
                                                {{ sessions.every(s => selectedChatIds.includes(s.id)) ? '✓' : (sessions.some(s => selectedChatIds.includes(s.id)) ? '−' : '') }}
                                            </div>
                                        </div>
                                        <div class="flex-1" @click="toggleChatDateExpand(date)">
                                            <div class="flex-c-gap-8">
                                                <span class="text-md-semibold"><qc-icon name="calendar" :size="14" /> {{ date }}</span>
                                                <span class="count-badge-sm">{{ sessions.length }}条对话</span>
                                            </div>
                                        </div>
                                        <div class="group-toggle-arrow" @click="toggleChatDateExpand(date)" :style="{transform: expandedChatDates.includes(date) ? 'rotate(90deg)' : ''}">▶</div>
                                    </div>
                                    <div v-if="expandedChatDates.includes(date)" class="date-group-records records-indent">
                                        <!-- v3.16 (16.7): 内层虚拟滚动 -->
                                        <!-- v3.16 (16.9): 行模板收敛至 qc-history-record -->
                                        <qc-virtual-list class="vlist-max-h-420" :items="sessions" :row-height="96">
                                            <template #default="{ item: session }">
                                        <qc-history-record :item="session" type="chat" time-format="time"></qc-history-record>
                                            </template>
                                        </qc-virtual-list>
                                    </div>
                                </div>
                            </template>
                        </div>

                        <!-- 按月聚合 -->
                        <div v-else-if="chatHistoryView === 'month' && allChatSessionsFlat.length > 0" class="ai-history-list">
                            <template v-for="(sessions, month) in chatGroupedByMonth" :key="month">
                                <div class="date-group-card" :style="{marginBottom: '8px'}">
                                    <div class="date-group-header">
                                        <div @click.stop="toggleSelectChatMonth(month)" class="history-checkbox flex-vcenter">
                                            <div class="checkbox-inner" :class="{'checked': sessions.every(s => selectedChatIds.includes(s.id))}" :style="sessions.some(s => selectedChatIds.includes(s.id)) && !sessions.every(s => selectedChatIds.includes(s.id)) ? {background: 'var(--primary-color)', borderColor: 'var(--primary-color)', opacity: '0.5'} : {}">
                                                {{ sessions.every(s => selectedChatIds.includes(s.id)) ? '✓' : (sessions.some(s => selectedChatIds.includes(s.id)) ? '−' : '') }}
                                            </div>
                                        </div>
                                        <div class="flex-1" @click="toggleChatMonthExpand(month)">
                                            <div class="flex-c-gap-8">
                                                <span class="text-md-semibold"><qc-icon name="calendar-days" :size="14" /> {{ month }}</span>
                                                <span class="count-badge-sm">{{ sessions.length }}条对话</span>
                                            </div>
                                        </div>
                                        <div class="group-toggle-arrow" @click="toggleChatMonthExpand(month)" :style="{transform: expandedChatMonths.includes(month) ? 'rotate(90deg)' : ''}">▶</div>
                                    </div>
                                    <div v-if="expandedChatMonths.includes(month)" class="date-group-records records-indent">
                                        <!-- v3.16 (16.7): 内层虚拟滚动 -->
                                        <!-- v3.16 (16.9): 行模板收敛至 qc-history-record -->
                                        <qc-virtual-list class="vlist-max-h-420" :items="sessions" :row-height="96">
                                            <template #default="{ item: session }">
                                        <qc-history-record :item="session" type="chat" time-format="datetime"></qc-history-record>
                                            </template>
                                        </qc-virtual-list>
                                    </div>
                                </div>
                            </template>
                        </div>

                        <!-- 按股票聚合 -->
                        <div v-else-if="allChatSessionsFlat.length > 0" class="ai-history-list">
                            <div class="group-border-card" v-for="(sessions, code) in chatGroupedByStock" :key="code">
                                <div class="date-group-header">
                                    <div @click.stop="toggleSelectChatStock(code)" class="history-checkbox flex-vcenter">
                                        <div class="checkbox-inner" :class="{'checked': sessions.every(s => selectedChatIds.includes(s.id))}" :style="sessions.some(s => selectedChatIds.includes(s.id)) && !sessions.every(s => selectedChatIds.includes(s.id)) ? {background: 'var(--primary-color)', borderColor: 'var(--primary-color)', opacity: '0.5'} : {}">
                                            {{ sessions.every(s => selectedChatIds.includes(s.id)) ? '✓' : (sessions.some(s => selectedChatIds.includes(s.id)) ? '−' : '') }}
                                        </div>
                                    </div>
                                    <div class="group-title-click" @click="toggleChatStockExpand(code)">
                                        <div class="flex-c-gap-8">
                                            <strong>{{ code }}</strong>
                                            <span class="color-tertiary">{{ sessions[0].stock_name }}</span>
                                            <span class="count-badge-sm">{{ sessions.length }}次</span>
                                        </div>
                                    </div>
                                    <span class="group-toggle-arrow" :style="{transform: expandedChatStocks.includes(code) ? 'rotate(90deg)' : ''}">▶</span>
                                </div>
                                <div class="records-indent-sm" v-if="expandedChatStocks.includes(code)">
                                    <!-- v3.16 (16.7): 内层虚拟滚动 -->
                                    <!-- v3.16 (16.9): 行模板收敛至 qc-history-record -->
                                    <qc-virtual-list class="vlist-max-h-420" :items="sessions" :row-height="96">
                                        <template #default="{ item: session }">
                                    <qc-history-record :item="session" type="chat" time-format="datetime"></qc-history-record>
                                        </template>
                                    </qc-virtual-list>
                                </div>
                            </div>
                        </div>
                        </template>
                        <template #pane>
                            <qc-stock-detail-dialog :embedded="true"></qc-stock-detail-dialog>
                        </template>
                        </qc-detail-split>
                        </div>
                    </div>

                    <!-- watchlist: 我的自选 (v1.10) -->
                    <div v-else-if="currentSubPage === 'watchlist'">
                        <!-- 批量操作工具栏 -->
                        <div class="card mb-4">
                            <div class="flex-between">
                                <div class="color-secondary">
                                    <span v-if="selectedWatchlistCodes.length > 0">已选择 <strong class="color-primary">{{ selectedWatchlistCodes.length }}</strong> 只股票</span>
                                    <span v-else>可选多只股票进行批量操作</span>
                                </div>
                                <div class="flex-gap-8">
                                    <el-button size="small" @click="selectAllWatchlist">{{ selectedWatchlistCodes.length === watchlist.length ? '取消全选' : '全选' }}</el-button>
                                    <el-button size="small" @click="currentSubPage = 'portfolio'"><qc-icon name="link" :size="14" /> 持仓组网</el-button>
                                    <el-button v-if="selectedWatchlistCodes.length > 0" size="small" type="primary" @click="batchEvaluateSelected" :disabled="aiLoading"><qc-icon name="bar-chart-3" :size="14" /> 评估选中</el-button>
                                    <el-button v-if="selectedWatchlistCodes.length > 0" size="small" type="danger" @click="batchRemoveWatchlist"><qc-icon name="trash-2" :size="14" /> 移除选中</el-button>
                                    <el-button v-if="selectedWatchlistCodes.length > 0" size="small" @click="clearWatchlistSelection">取消选择</el-button>
                                    <el-button v-if="selectedWatchlistCodes.length === 0" size="small" type="primary" @click="batchEvaluateWatchlist" :disabled="aiLoading"><qc-icon name="bar-chart-3" :size="14" /> 批量评估</el-button>
                                    <el-button v-if="selectedWatchlistCodes.length === 0" size="small" type="danger" @click="clearWatchlist"><qc-icon name="trash-2" :size="14" /> 清空自选</el-button>
                                    <el-button v-if="selectedWatchlistCodes.length === 0" size="small" @click="preloadWatchlistKline" :loading="preloadingKline"><qc-icon name="refresh" :size="14" /> 预加载K线</el-button>
                                </div>
                            </div>
                        </div>
                        <div class="card">
                            <div class="card-title">{{ t('ai.myWatchlist') }} <span class="card-title-hint">共 {{ watchlist.length }} 只</span></div>
                            <!-- V5.19 (F4): 中栏列表 + 右栏详情工作区 (弹窗模式时仅列表全宽, 面板不渲染) -->
                            <qc-detail-split :enabled="detailSplitEnabled">
                            <template #list>
                            <!-- v3.17.7 实时化 (FR-3.17.7): 自选实时报价区（WS；数据不可达降级占位，不阻塞其它功能） -->
                            <div v-if="watchlist.length > 0" class="rt-bar" :class="{'rt-degraded': realtimeDegraded || realtimeWsState === 'offline'}">
                                <span class="rt-title">实时报价</span>
                                <!-- 6.6 (T-6.6.6, PRD FR-6.6.2): 四态统一文案。
                                     此前未连接/连接中/离线都显示「连接中...」，用户无法判断是否真连上。 -->
                                <span v-if="realtimeDegraded || realtimeWsState === 'offline'" class="rt-degraded-text">
                                    {{ degradedNotice() }}
                                </span>
                                <span v-else-if="realtimeWsState === 'open'" class="rt-live">{{ realtimeWsStateText() }}</span>
                                <span v-else class="rt-connecting">{{ realtimeWsStateText() }}</span>
                                <!-- v7.58 (FR-758-U04): 数据态与连接态分离 -->
                                <span v-if="realtimeDataStatusText()" class="rt-data-status" :class="{'rt-data-stale': realtimeDegraded || realtimeWsState !== 'open'}">{{ realtimeDataStatusText() }}</span>
                            </div>
                            <!-- v7.58 (FR-759-U07): 今日实时信号聚合条 -->
                            <div v-if="watchlist.length > 0" class="rt-signal-bar">
                                <span class="rt-signal-label">实时信号</span>
                                <span class="rt-signal-text" :class="{'rt-signal-has': realtimeSignalSummary().text !== '暂无预警'}">{{ realtimeSignalSummary().text }}</span>
                            </div>
                            <!-- 搜索添加 -->
                            <div class="flex-gap-8-mb12">
                                <el-input class="flex-1" v-model="watchlistSearch" placeholder="输入股票代码或名称搜索..." size="small" @input="searchStockForWatchlist" clearable/>
                            </div>
                            <div v-if="watchlistResults.length" class="watchlist-search-results">
                                <div v-for="r in watchlistResults" :key="r.code" class="watchlist-search-item hover-row" @click="addSearchResult(r)">
                                    <span><strong>{{ r.code }}</strong> <span class="color-tertiary">{{ r.name }}</span></span>
                                    <span class="watchlist-add-hint">+ 添加</span>
                                </div>
                            </div>
                            <!-- 排序栏 -->
                            <div v-if="watchlist.length > 1" class="watchlist-sort-bar">
                                <span class="watchlist-sort-label">排序:</span>
                                <el-radio-group v-model="watchlistSort" size="small">
                                    <el-radio-button value="default">默认</el-radio-button>
                                    <el-radio-button value="name">名称</el-radio-button>
                                    <el-radio-button value="added">加入时间</el-radio-button>
                                    <el-radio-button value="score">评分</el-radio-button>
                                    <el-radio-button value="chg">涨跌幅</el-radio-button>
                                    <el-radio-button value="signal">信号</el-radio-button>
                                </el-radio-group>
                            </div>
                            <!-- v3.17.9 (FR-3.17.9): 自选加载骨架屏（数据到达前展示, 到达后替换） -->
                            <qc-state-panel v-if="watchlistLoading" type="loading"></qc-state-panel>
                            <!-- 空状态 -->
                            <!-- v3.16 (16.7): 离线检测 -->
                            <qc-state-panel v-else-if="!isOnline && watchlist.length === 0" type="offline" @retry="loadWatchlist"></qc-state-panel>
                            <div v-else-if="watchlist.length === 0" class="watchlist-empty">
                                <div class="watchlist-empty-icon"><qc-icon name="star" :size="32" /></div>
                                <div class="watchlist-empty-title">暂无自选股</div>
                                <div class="watchlist-empty-hint">搜索股票代码或名称添加</div>
                            </div>
                            <!-- 自选列表 -->
                            <div v-else>
                                <!-- 6.6 (T-6.6.2, PRD FR-6.6.1/AC-15): 渲染守卫降级面板。
                                     仅在「有计数却零行」时出现, 把静默空白变成可解释故障态。 -->
                                <div v-if="watchlistRenderGuard" class="watchlist-render-guard" role="alert">
                                    <div class="wl-guard-icon"><qc-icon name="alert-triangle" :size="18" /></div>
                                    <div class="wl-guard-body">
                                        <div class="wl-guard-title">自选列表未能渲染</div>
                                        <div class="wl-guard-desc">
                                            已加载 {{ watchlistRenderGuard.expected }} 只，但未生成任何列表行。
                                            可能原因：前端包体版本不一致 / 组件加载失败。
                                        </div>
                                    </div>
                                    <div class="wl-guard-actions">
                                        <el-button size="small" @click="exportPageDiagnostics()">导出诊断信息</el-button>
                                        <el-button size="small" type="primary" @click="reloadPage()">重新加载页面</el-button>
                                    </div>
                                </div>
                                <!-- 6.6 (T-6.6.1, PRD FR-6.6.1): 并列显式声明行高与退化阈值。
                                     ≤50 只走普通渲染(真实 DOM 行, 可计数/可 Ctrl+F), >50 只仍走虚拟滚动。
                                     现场「共 13 只但零行」属虚拟化在 slot 内空渲染, 退化后从根上不成立。 -->
                                <qc-virtual-list class="vlist-h-calc watchlist-vlist" :items="sortedWatchlist" :row-height="detailSplitEnabled ? 76 : 56" :plain-threshold="50" :aria-label="t('a11y.watchlistList')">
                                    <template #default="{ item: stock }">
                                    <!-- v3.17.8 (FR-3.17.8): 移动端左滑露出删除操作（.swipe-reveal），长按复制代码 -->
                                    <div class="watchlist-item swipe-reveal" :data-copy-code="stock.code" :data-ctx-code="stock.code" :data-ctx-name="stock.name" data-ctx-context="watchlist" @click="detailSplitEnabled ? showStockDetail(stock.code) : showStockKline(stock.code, stock.name)" :aria-current="(detailSplitEnabled && stockDetail && stockDetail.stock === stock.code) ? 'true' : null" :class="{'watchlist-item-selected': selectedWatchlistCodes.includes(stock.code), 'is-active': detailSplitEnabled && stockDetail && stockDetail.stock === stock.code}">
                                        <div class="swipe-reveal-main">
                                        <!-- 6.3.1 (T-6.3.1.4): 复选框补角色/选中态/键盘可操作（读屏可勾选自选股） -->
                                        <div class="watchlist-checkbox" role="checkbox" tabindex="0"
                                             :aria-checked="selectedWatchlistCodes.includes(stock.code) ? 'true' : 'false'"
                                             :aria-label="t('a11y.selectWatchStock', { code: stock.code, name: stock.name })"
                                             @click.stop="toggleSelectWatchlist(stock.code)"
                                             @keydown.enter.prevent="toggleSelectWatchlist(stock.code)"
                                             @keydown.space.prevent="toggleSelectWatchlist(stock.code)">
                                            <span v-if="selectedWatchlistCodes.includes(stock.code)" class="watchlist-checkbox-check">✓</span>
                                        </div>
                                        <div class="watchlist-info">
                                            <span class="watchlist-code">{{ stock.code }}</span>
                                            <span class="watchlist-name">{{ stock.name }}</span>
                                            <span v-if="batchRunning && batchStatuses[stock.code]==='running'" class="watchlist-status spinning"><qc-icon name="loader" :size="12" /></span>
                                            <!-- V6.6: getWatchlistScore().color 函数计算色，保留内联 -->
                                            <span v-else-if="getWatchlistScore(stock.code)" class="watchlist-score-badge" :style="{background: getWatchlistScore(stock.code).bg, color: getWatchlistScore(stock.code).color}">
                                                {{ fmtNum(getWatchlistScore(stock.code).score) }}
                                            </span>
                                        </div>
                                        <div class="watchlist-actions">
                                            <el-button size="small" @click.stop="watchlistEvaluate(stock.code, stock.name)" :disabled="aiLoading"><qc-icon name="bar-chart-3" :size="14" /> <span class="wl-btn-label">评估</span></el-button>
                                            <el-button size="small" @click.stop="showStockKline(stock.code, stock.name)"><qc-icon name="trending-up" :size="14" /> <span class="wl-btn-label">K线</span></el-button>
                                            <el-button size="small" type="danger" text @click.stop="removeFromWatchlist(stock.code)" aria-label="从自选删除"><qc-icon name="trash-2" :size="14" /></el-button>
                                        </div>
                                        <!-- v3.17.7 实时化 (FR-3.17.7): 实时报价（涨跌色/涨跌幅/量比/涨速 + 预警）
                                             V5.19 (F4): 移出 .watchlist-info 至行级 — 双栏窄栏时占满整行成为第二行 -->
                                        <div v-if="realtimeQuotes[stock.code]" class="watchlist-quote" :class="{'quote-stale': realtimeQuoteDelayed(stock.code)}" :title="realtimeQuoteTitle(stock.code)">
                                            <!-- V6.6: realtimeQuoteColor() 实时涨跌计算色，保留内联 -->
                                            <span class="quote-price" :style="{color: realtimeQuoteColor(stock.code)}">{{ realtimePriceText(stock.code) }}</span>
                                            <span class="quote-pct" :style="{color: realtimeQuoteColor(stock.code)}">{{ realtimePctText(stock.code) }}</span>
                                            <!-- 6.6 (T-6.6.43, PRD FR-6.6.9 / 决策 D9): 无数据时**整项隐藏**。
                                                 旧实现无条件输出「涨速 {{...}}%」, 上游不返回 rise_speed 时
                                                 就会渲染成孤立的「涨速 %」—— 用户看到的是一个残缺的百分号
                                                 (AC-18 明确禁止 --% 与空项)。量比同理。 -->
                                            <!-- 判定必须同时排除 '' 与 '--': quoteFmt.num 对无数据返回 '--',
                                                 只判 !== '' 会渲染出「涨速 --%」—— 正是 AC-18 禁止的形态。 -->
                                            <span v-if="realtimeRatioAvailable(stock.code, 'volume_ratio')" class="quote-meta">量比 {{ realtimeRatioText(stock.code, 'volume_ratio') }}</span>
                                            <span v-if="realtimeRatioAvailable(stock.code, 'rise_speed')" class="quote-meta">涨速 {{ realtimeRatioText(stock.code, 'rise_speed') }}%</span>
                                            <span v-if="quoteWarningFor(stock.code)" class="rt-warn-tag">{{ quoteWarningFor(stock.code) }}</span>
                                            <!-- v7.58 (FR-758-U03): 延迟/收盘弱标识（不隐藏数值） -->
                                            <span v-if="realtimeQuoteDelayed(stock.code)" class="quote-delay-tag">延迟</span>
                                            <span v-else-if="realtimeQuoteClosed()" class="quote-closed-tag">已收盘</span>
                                        </div>
                                        <div v-else-if="realtimeWsState !== 'idle'" class="watchlist-quote quote-placeholder">等待行情</div>
                                        </div>
                                        <div class="swipe-reveal-actions">
                                            <el-button size="small" type="danger" @click.stop="removeFromWatchlist(stock.code)"><qc-icon name="trash-2" :size="14" /> 删除</el-button>
                                        </div>
                                    </div>
                                    </template>
                                </qc-virtual-list>
                            </div>
                            </template>
                            <template #pane>
                                <qc-stock-detail-dialog :embedded="true"></qc-stock-detail-dialog>
                            </template>
                            </qc-detail-split>
                        </div>
                    </div>

                    <!-- v5.4.0 (FR-5.4.4): 重点跟踪视图 -->
                    <!-- 6.3.1 (T-6.3.1.3): 空/错误态由 FocusView 上报, 页面侧统一面板承接 -->
                    <div v-else-if="currentSubPage === 'focus'">
                        <qc-state-panel v-if="focusState.error" type="error" @retry="reloadFocus"></qc-state-panel>
                        <qc-state-panel v-else-if="focusState.empty" type="empty" icon="target" :title="t('state.emptyFocus')" :desc="t('state.descEmptyFocus')" action-text="添加自选" action-key="go_watchlist"></qc-state-panel>
                        <qc-focus-view ref="focusViewRef" v-show="!focusState.error && !focusState.empty" @load-state="onFocusLoadState"></qc-focus-view>
                    </div>

                    <!-- v3.17.8 (FR-3.17.5): 组合/模拟持仓视图 代码起点 -->
                    <div v-else-if="currentSubPage === 'portfolio'" class="portfolio-view">
                        <!-- 组合汇总条 -->
                        <div class="card portfolio-summary-card">
                            <div class="card-title">{{ t('ai.portfolioSummary') }}<span v-if="portfolioRtHint" class="portfolio-rt-hint">{{ portfolioRtHint }}</span></div>
                            <div class="portfolio-summary-row">
                                <div class="portfolio-summary-item">
                                    <div class="portfolio-summary-label">总市值</div>
                                    <div class="portfolio-summary-value">{{ fmtNum(summary && summary.total_market_value, 2) }}</div>
                                </div>
                                <div class="portfolio-summary-item">
                                    <div class="portfolio-summary-label">总成本</div>
                                    <div class="portfolio-summary-value">{{ fmtNum(summary && summary.total_cost, 2) }}</div>
                                </div>
                                <div class="portfolio-summary-item">
                                    <div class="portfolio-summary-label">浮动盈亏</div>
                                    <div class="portfolio-summary-value" :class="signClass(summary && summary.float_profit)">{{ fmtSigned(summary && summary.float_profit) }}</div>
                                </div>
                                <div class="portfolio-summary-item">
                                    <div class="portfolio-summary-label">当日收益</div>
                                    <div class="portfolio-summary-value" :class="signClass(summary && summary.day_profit)">{{ fmtSigned(summary && summary.day_profit) }}</div>
                                </div>
                                <div class="portfolio-summary-item">
                                    <div class="portfolio-summary-label">累计收益</div>
                                    <div class="portfolio-summary-value" :class="signClass(summary && summary.cumulative_profit)">{{ fmtSigned(summary && summary.cumulative_profit) }}</div>
                                </div>
                                <div class="portfolio-summary-item">
                                    <div class="portfolio-summary-label">持仓收益率</div>
                                    <div class="portfolio-summary-value" :class="signClass(summary && summary.float_profit_pct)">{{ fmtSignedPct(summary && summary.float_profit_pct) }}</div>
                                </div>
                            </div>
                            <div v-if="summary && summary.note" class="portfolio-summary-note">{{ summary.note }}</div>
                        </div>

                        <!-- v7.25 (FR-7): 持仓组网 — 自选同步 / 重新均分 / 自动同步 -->
                        <div class="card">
                            <div class="card-title">{{ t('ai.portfolioNetwork') }}</div>
                            <div class="portfolio-network-bar">
                                <el-button size="small" type="primary" :loading="networkSyncing" @click="syncNetwork(false)">{{ t('ai.portfolioSyncWatchlist') }}</el-button>
                                <el-button size="small" :loading="networkSyncing" @click="syncNetwork(true)">{{ t('ai.portfolioRebalance') }}</el-button>
                                <el-switch v-model="autoSync" :active-text="t('ai.portfolioAutoSync')" @change="setAutoSync" />
                                <span class="text-xs-tertiary">{{ t('ai.portfolioAutoSyncHint') }}</span>
                                <el-button size="small" text :loading="networkLoading" @click="loadNetworkDiff">{{ t('ai.portfolioRefreshDiff') }}</el-button>
                            </div>
                            <div class="portfolio-network-summary">
                                <span>{{ t('ai.portfolioTotalCapital') }} {{ money(networkSummary.totalCapital) }}</span>
                                <span>{{ t('ai.portfolioInvested') }} {{ money(networkSummary.invested) }}</span>
                                <span>{{ t('ai.portfolioCashLeft') }} {{ money(networkSummary.cash) }}</span>
                                <span>{{ t('ai.portfolioTargetCount') }} {{ networkSummary.count }}</span>
                                <span>{{ t('ai.portfolioLotRule') }}</span>
                            </div>
                            <div v-if="networkSummary.toAdd" class="portfolio-network-hint">
                                {{ t('ai.portfolioToAdd', { n: networkSummary.toAdd }) }}<template v-if="networkAddNames">：{{ networkAddNames }}</template>
                            </div>
                            <div v-if="networkSummary.onlyInPortfolio" class="portfolio-network-hint">
                                {{ t('ai.portfolioOnlyInPortfolio', { n: networkSummary.onlyInPortfolio }) }}
                            </div>
                        </div>

                        <!-- 组合收益曲线 -->
                        <div class="card portfolio-chart-card">
                            <div class="portfolio-chart-head">
                                <div class="card-title">{{ t('ai.portfolioCurve') }}</div>
                                <el-radio-group v-model="equityDays" size="small" @change="loadEquity(equityDays)">
                                    <el-radio-button :value="7">近7日</el-radio-button>
                                    <el-radio-button :value="30">近30日</el-radio-button>
                                    <el-radio-button :value="90">近90日</el-radio-button>
                                </el-radio-group>
                            </div>
                            <qc-state-panel v-if="equityLoading" type="loading"></qc-state-panel>
                            <!-- v7.37 (R4 / R4-18): 收益曲线空态统一为图标+说明+行动 -->
                            <qc-state-panel v-else-if="!equityHasData" type="empty" icon="bar-chart-3" :title="t('common.emptyTitle')"
                                :desc="equityNote || t('common.emptyDesc')">
                                <template #action>
                                    <el-button size="small" type="primary" @click="loadEquity(equityDays)">刷新数据</el-button>
                                </template>
                            </qc-state-panel>
                            <div v-else id="portfolioEquityChart" class="portfolio-equity-chart"></div>
                            <div v-if="equityNote" class="portfolio-chart-note">{{ equityNote }}</div>
                        </div>

                        <!-- 持仓明细 / 调仓记录 -->
                        <div class="card">
                            <div class="portfolio-title-row">
                                <el-radio-group v-model="portfolioTab" size="small">
                                    <el-radio-button value="positions">持仓明细</el-radio-button>
                                    <el-radio-button value="trades">调仓记录</el-radio-button>
                                    <el-radio-button value="risk">风控</el-radio-button>
                                </el-radio-group>
                                <el-button size="small" type="primary" @click="showAddForm = !showAddForm">{{ showAddForm ? '收起表单' : '新增持仓' }}</el-button>
                                <el-button size="small" @click="openPlanDialog">均分建仓</el-button>
                            </div>

                            <!-- 新增持仓表单 -->
                            <div v-if="showAddForm" class="portfolio-add-form">
                                <el-input v-model="addForm.stock_code" placeholder="股票代码" size="small" class="portfolio-form-item" clearable />
                                <el-input v-model="addForm.stock_name" placeholder="股票名称(可选)" size="small" class="portfolio-form-item" clearable />
                                <el-input-number v-model="addForm.cost_price" :min="0" :precision="3" size="small" class="portfolio-form-item" placeholder="成本价" />
                                <el-input-number v-model="addForm.quantity" :min="0" :precision="2" size="small" class="portfolio-form-item" placeholder="数量" />
                                <el-button type="primary" size="small" :loading="addSaving" @click="addPosition">保存持仓</el-button>
                            </div>

                            <!-- 持仓列表 -->
                            <template v-if="portfolioTab === 'positions'">
                                <qc-state-panel v-if="loading" type="loading"></qc-state-panel>
                                <qc-state-panel v-else-if="!isOnline" type="offline" @retry="loadPortfolio"></qc-state-panel>
                                <qc-state-panel v-else-if="loadError" type="error" @retry="loadPortfolio"></qc-state-panel>
                                <div v-else-if="positions.length === 0" class="portfolio-empty">
                                    <div class="portfolio-empty-title">暂无持仓，添加一只股票开始跟踪</div>
                                </div>
                                <div v-else class="portfolio-table-wrap">
                                    <table class="portfolio-table">
                                        <thead>
                                            <tr>
                                                <th>代码 / 名称</th>
                                                <th>成本价</th>
                                                <th>数量</th>
                                                <th>现价</th>
                                                <th>市值</th>
                                                <th>浮动盈亏</th>
                                                <th>当日涨跌</th>
                                                <th>操作</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <tr v-for="p in positions" :key="p.stock_code" :data-ctx-code="p.stock_code" :data-ctx-name="p.stock_name" data-ctx-context="portfolio">
                                                <td>
                                                    <div class="portfolio-stock">{{ p.stock_name }}</div>
                                                    <div class="portfolio-code">{{ p.stock_code }}</div>
                                                </td>
                                                <td>{{ fmtNum(p.cost_price, 3) }}</td>
                                                <td>{{ fmtNum(p.quantity, 2) }}</td>
                                                <td>{{ p.close != null ? fmtNum(p.close, 2) : '数据暂不可用' }}</td>
                                                <td>{{ p.market_value != null ? fmtNum(p.market_value, 2) : '—' }}</td>
                                                <td>
                                                    <span v-if="p.float_profit != null" :class="signClass(p.float_profit)">{{ fmtSigned(p.float_profit) }} ({{ fmtSignedPct(p.float_profit_pct) }})</span>
                                                    <span v-else class="portfolio-na">数据暂不可用</span>
                                                </td>
                                                <td>
                                                    <span v-if="p.pct_chg != null" :class="signClass(p.pct_chg)">{{ fmtSignedPct(p.pct_chg) }}</span>
                                                    <span v-else class="portfolio-na">--</span>
                                                </td>
                                                <td>
                                                    <!-- V5.3.0 (T-5.3.3.4): 详情按钮 — 打开股票详情弹窗 (含跳转日历) -->
                                                    <el-button size="small" @click="showStockDetail(p.stock_code)">详情</el-button>
                                                    <el-button size="small" @click="openTradeForm(p.stock_code, p.stock_name)">调仓</el-button>
                                                    <el-button size="small" type="danger" text @click="removePosition(p.stock_code)">删除</el-button>
                                                </td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </template>

                            <!-- 调仓记录 -->
                            <template v-else-if="portfolioTab === 'trades'">
                                <div v-if="trades.length === 0" class="portfolio-empty">
                                    <div class="portfolio-empty-title">暂无调仓记录</div>
                                </div>
                                <div v-else class="portfolio-trades-list">
                                    <div v-for="t in trades" :key="t.id" class="portfolio-trade-item">
                                        <div class="portfolio-trade-main">
                                            <span class="portfolio-trade-action" :class="t.action === 'buy' ? 'portfolio-buy' : 'portfolio-sell'">{{ t.action === 'buy' ? '买入' : '卖出' }}</span>
                                            <span class="portfolio-trade-stock">{{ t.stock_name }} {{ t.stock_code }}</span>
                                        </div>
                                        <div class="portfolio-trade-meta">价格 {{ fmtNum(t.price, 3) }} × {{ fmtNum(t.quantity, 2) }} · {{ t.trade_date || t.created_at }}</div>
                                        <div v-if="t.note" class="portfolio-trade-note">{{ t.note }}</div>
                                    </div>
                                </div>
                            </template>

                            <!-- V5.0.3 T-5.0.34: 风控 Tab (指标卡/规则/再平衡建议) -->
                            <template v-else-if="portfolioTab === 'risk'">
                                <qc-state-panel v-if="riskLoading" type="loading"></qc-state-panel>
                                <div v-else-if="!riskHasData && riskData.rules.length === 0" class="portfolio-chart-empty">{{ riskNote || '暂无风险数据' }}</div>
                                <div v-else class="portfolio-risk-panel">
                                    <div v-if="riskHasData" class="portfolio-risk-section">
                                        <div class="portfolio-risk-section-title">组合风险指标</div>
                                        <div class="portfolio-risk-grid">
                                            <div v-for="item in riskMetricList" :key="item.key" class="portfolio-risk-metric">
                                                <div class="portfolio-risk-label">{{ item.label }}</div>
                                                <div class="portfolio-risk-value">{{ item.value }}</div>
                                            </div>
                                        </div>
                                    </div>
                                    <div class="portfolio-risk-section">
                                        <div class="portfolio-risk-section-title">风控规则 <span class="portfolio-risk-sub">(集中度/止损/止盈/回撤熔断)</span></div>
                                        <div v-for="rule in riskData.rules" :key="rule.rule_id" class="portfolio-rule-item" :class="rule.triggered ? 'portfolio-rule-warn' : ''">
                                            <span class="portfolio-rule-badge" :class="rule.triggered ? 'portfolio-rule-badge-warn' : 'portfolio-rule-badge-ok'">{{ rule.triggered ? '触发' : '正常' }}</span>
                                            <span class="portfolio-rule-type">{{ rule.type }}</span>
                                            <span class="portfolio-rule-msg">{{ rule.message || (rule.triggered ? '' : '未触发') }}</span>
                                        </div>
                                    </div>
                                    <div v-if="riskData.rebalance" class="portfolio-risk-section">
                                        <div class="portfolio-risk-section-title">再平衡建议 <span class="portfolio-risk-sub">(波动率目标仓位 vs 当前权重)</span></div>
                                        <div class="portfolio-table-wrap">
                                            <table class="portfolio-table">
                                                <thead><tr><th>标的</th><th>当前权重</th><th>目标权重</th><th>调整</th></tr></thead>
                                                <tbody>
                                                    <tr v-for="(diff, code) in riskData.rebalance.diffs" :key="code">
                                                        <td>{{ code }}</td>
                                                        <td>{{ fmtNum(riskData.rebalance.current[code], 4) }}</td>
                                                        <td>{{ fmtNum(riskData.rebalance.targets[code], 4) }}</td>
                                                        <td :class="signClass(diff * 100)">{{ fmtSignedPct(diff * 100) }}</td>
                                                    </tr>
                                                </tbody>
                                            </table>
                                        </div>
                                    </div>
                                    <div v-if="riskNote" class="portfolio-chart-note">{{ riskNote }}</div>
                                </div>
                            </template>
                        </div>

                        <!-- 调仓弹窗 -->
                        <el-dialog v-model="tradeFormVisible" title="记录调仓" width="440px" append-to-body>
                            <div class="portfolio-trade-form">
                                <div class="portfolio-trade-row">
                                    <span class="portfolio-trade-label">股票</span>
                                    <span class="portfolio-trade-stock">{{ tradeForm.stock_code }} {{ tradeForm.stock_name }}</span>
                                </div>
                                <div class="portfolio-trade-row">
                                    <span class="portfolio-trade-label">方向</span>
                                    <el-radio-group v-model="tradeForm.action" size="small">
                                        <el-radio-button value="buy">买入</el-radio-button>
                                        <el-radio-button value="sell">卖出</el-radio-button>
                                    </el-radio-group>
                                </div>
                                <div class="portfolio-trade-row">
                                    <span class="portfolio-trade-label">价格</span>
                                    <el-input-number v-model="tradeForm.price" :min="0" :precision="3" size="small" />
                                </div>
                                <div class="portfolio-trade-row">
                                    <span class="portfolio-trade-label">数量</span>
                                    <el-input-number v-model="tradeForm.quantity" :min="0" :precision="2" size="small" />
                                </div>
                                <div class="portfolio-trade-row">
                                    <span class="portfolio-trade-label">日期</span>
                                    <el-date-picker v-model="tradeForm.trade_date" type="date" size="small" value-format="YYYY-MM-DD" placeholder="默认今天" />
                                </div>
                                <div class="portfolio-trade-row">
                                    <span class="portfolio-trade-label">备注</span>
                                    <el-input v-model="tradeForm.note" size="small" placeholder="可选" />
                                </div>
                            </div>
                            <template #footer>
                                <el-button size="small" @click="tradeFormVisible = false">取消</el-button>
                                <el-button type="primary" size="small" :loading="tradeSaving" @click="submitTrade">保存</el-button>
                            </template>
                        </el-dialog>

                        <!-- v7.19 (FR-6): 自选等权均分建仓 (整手取整, 尾差留现金) -->
                        <el-dialog v-model="planVisible" title="自选均分建仓" width="800px" append-to-body>
                            <div class="qc-plan-bar">
                                <span class="qc-plan-label">总资金(元)</span>
                                <el-input-number v-model="planForm.total_capital" :min="10000" :step="100000" size="small" controls-position="right" class="qc-plan-capital" />
                                <el-button v-for="cap in PLAN_QUICK_CAPITAL" :key="cap" size="small" :type="planForm.total_capital === cap ? 'primary' : 'default'" @click="setPlanCapital(cap)">{{ cap / 10000 }} 万</el-button>
                                <el-button size="small" :loading="planLoading" @click="previewPlan">重新计算</el-button>
                            </div>
                            <div class="qc-plan-note">标的取自全部自选股，按等权均分后向下取整到整手（沪深 100 股 / 科创板 200 股），不足一手的零头留作现金，不会超出总资金。</div>
                            <qc-state-panel v-if="planLoading" type="loading"></qc-state-panel>
                            <template v-else-if="planPreview && planPreview.items.length">
                                <div class="qc-plan-table-wrap">
                                    <table class="qc-plan-table">
                                        <thead>
                                            <tr>
                                                <th>代码 / 名称</th>
                                                <th>现价</th>
                                                <th>手数</th>
                                                <th>数量(股)</th>
                                                <th>金额(元)</th>
                                                <th>占比</th>
                                                <th>备注</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <tr v-for="row in planPreview.items" :key="row.stock_code" :class="row.lots ? '' : 'qc-plan-row-skip'">
                                                <td>
                                                    <div class="qc-plan-name">{{ row.stock_name }}</div>
                                                    <div class="qc-plan-code">{{ row.stock_code }}</div>
                                                </td>
                                                <td>{{ fmtNum(row.price, 2) }}</td>
                                                <td>{{ row.lots }}</td>
                                                <td>{{ fmtNum(row.quantity, 0) }}</td>
                                                <td>{{ money(row.amount) }}</td>
                                                <td>{{ fmtPct(row.weight_actual * 100) }}</td>
                                                <td class="qc-plan-row-note">{{ row.note || '—' }}</td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                                <div v-if="planTotals" class="qc-plan-summary">
                                    <span>标的 <b>{{ planTotals.count }}</b> 只</span>
                                    <span>投入 <b>{{ money(planTotals.invested) }}</b> 元</span>
                                    <span>留作现金 <b>{{ money(planTotals.cash) }}</b> 元（{{ fmtPct(planTotals.cashPct) }}）</span>
                                    <span v-if="planTotals.skipped">跳过 <b>{{ planTotals.skipped }}</b> 只</span>
                                </div>
                                <div v-if="planTotals && planTotals.warnings.length" class="qc-plan-warn">
                                    <div v-for="(w, i) in planTotals.warnings" :key="i">{{ w }}</div>
                                </div>
                                <el-checkbox v-model="planForm.overwrite" class="qc-plan-overwrite">覆盖现有持仓（清空后按计划重建）</el-checkbox>
                            </template>
                            <div v-else class="qc-plan-empty">{{ planNote || '自选股为空，或现价暂不可用' }}</div>
                            <template #footer>
                                <el-button size="small" @click="planVisible = false">取消</el-button>
                                <el-button type="primary" size="small" :loading="planApplying" :disabled="!planPreview || !planPreview.position_count" @click="applyPlan">确认建仓</el-button>
                            </template>
                        </el-dialog>
                    </div>
                </div>`;window.__quantModules=window.__quantModules||{};window.__quantModules.aiPage=window.__quantModules.aiPage||{};window.__quantModules.aiPage.view=window.__quantModules.aiPage.part1+window.__quantModules.aiPage.part2;(function(){const{inject:u}=Vue;window.__quantComponents=window.__quantComponents||{},window.__quantComponents.AiPage={name:"qc-ai-page",template:window.__quantModules.aiPage.view,setup(){const{ref:i,watch:E,onUnmounted:O}=Vue,s=u("qcState");if(!s)return{};function n(){if(!s.hasMoreAiHistory||!s.loadMoreAiHistory||s.currentPage.value!=="ai"||s.currentSubPage.value!=="history")return;const l=document.documentElement;l.scrollTop+window.innerHeight>=l.scrollHeight-300&&s.loadMoreAiHistory()}window.addEventListener("scroll",n,{passive:!0}),O(()=>window.removeEventListener("scroll",n));const d=i(null),z=i(!1),v=i(!1),H=[{key:"n5",label:"5 日"},{key:"n10",label:"10 日"},{key:"n20",label:"20 日"}];function N(l){return!l||l.total===0||l.rate===null||l.rate===void 0?"--":l.rate.toFixed(2)+"%"}const F=i(5);function g(l){F.value=l}function P(l,f){if(!l)return"--";if(l.available===!1)return"— 数据不可达";const h=l["hit_n"+f];return h===!0?"✓ 命中":h===!1?"✗ 未中":"– 中性/待验证"}async function k(){z.value=!0,v.value=!1;try{const f=await(await fetch("/api/ai/track")).json();d.value=f&&f.success?f.data:null}catch(l){console.warn("[eval-track] 评估命中率加载失败:",l),d.value=null,v.value=!0}finally{z.value=!1}}E(function(){return s.currentPage.value+"/"+s.currentSubPage.value},function(l){l==="ai/evaluation-analysis"&&k()},{immediate:!0});const w=window.__quantModules&&window.__quantModules.portfolio?window.__quantModules.portfolio.create({}):{},{positions:m,summary:S,trades:R,loading:b,loadError:j,showAddForm:r,addForm:x,addSaving:M,tradeFormVisible:B,tradeForm:W,tradeSaving:ot,portfolioTab:it,equityDays:$,equityLoading:Y,equityNote:J,equityHasData:X,loadPortfolio:nt,addPosition:ut,removePosition:Z,openTradeForm:kt,submitTrade:wt,loadTrades:pt,loadEquity:ht,fmtSigned:ct,fmtSignedPct:A,signClass:_t,riskTab:qt,riskLoading:vt,riskNote:St,riskHasData:tt,riskData:mt,riskMetricList:rt,loadRisk:ft,planVisible:Q,planLoading:G,planApplying:L,planPreview:xt,planNote:K,planForm:et,PLAN_QUICK_CAPITAL:yt,planTotals:U,money:a,setPlanCapital:o,openPlanDialog:_,previewPlan:q,applyPlan:I,networkDiff:V,networkLoading:C,networkSyncing:dt,autoSync:at,networkSummary:Tt,networkAddNames:zt,loadNetworkDiff:Ct,syncNetwork:Mt,setAutoSync:Dt}=w;E(m,function(l){window.__quantModules&&window.__quantModules.pinyin&&window.__quantModules.pinyin.registerExtraStocks((l||[]).map(function(f){return{code:f.stock_code,name:f.stock_name||f.stock_code}}))},{deep:!0}),E(function(){return s.currentPage.value+"/"+s.currentSubPage.value},function(l){l==="ai/portfolio"?Promise.resolve(nt()).then(function(){X.value||ht($?$.value:30)}):l==="ai/overview"&&nt()},{immediate:!0});let Et="",gt=!1;E(function(){const l=s.currentSubPage&&s.currentSubPage.value,f=!!(s.detailSplitEnabled&&s.detailSplitEnabled.value),h={sub:l,split:f,kind:"",view:"",key:"",first:null,expandList:null,expandFn:null};if(l==="history"){const T=s.aiHistoryView&&s.aiHistoryView.value||"date",st=T==="date"?s.groupedByDate:T==="month"?s.groupedByMonth:s.aiHistoryByStock,bt=st&&st.value||{},lt=Object.keys(bt);h.kind="history",h.view=T,h.key=lt.length?lt[0]:"",h.first=lt.length&&(bt[lt[0]]||[])[0]||null,h.expandList=T==="date"?s.expandedDates:T==="month"?s.expandedMonths:s.expandedStocks,h.expandFn=T==="date"?s.toggleDateExpand:T==="month"?s.toggleMonthExpand:s.toggleStockExpand}else if(l==="chat_history"){const T=s.chatHistoryView&&s.chatHistoryView.value||"date",st=T==="date"?s.chatGroupedByDate:T==="month"?s.chatGroupedByMonth:s.chatGroupedByStock,bt=st&&st.value||{},lt=Object.keys(bt);h.kind="chat",h.view=T,h.key=lt.length?lt[0]:"",h.first=lt.length&&(bt[lt[0]]||[])[0]||null,h.expandList=T==="date"?s.expandedChatDates:T==="month"?s.expandedChatMonths:s.expandedChatStocks,h.expandFn=T==="date"?s.toggleChatDateExpand:T==="month"?s.toggleChatMonthExpand:s.toggleChatStockExpand}return h},function(l){if(!l.split||!l.first||!l.kind)return;const f=l.sub!==Et,h=s.stockDetail&&s.stockDetail.value,T=!!(h&&h.stock);if(!f&&T||gt)return;Et=l.sub,gt=!0;try{l.key&&l.expandList&&l.expandFn&&l.expandList.value&&l.expandList.value.indexOf(l.key)<0&&l.expandFn(l.key)}catch{}const st=l.kind==="history"?s.viewAiResult(l.first):s.viewChatSession(l.first);st&&typeof st.finally=="function"?st.finally(function(){gt=!1}):gt=!1},{immediate:!0});const t=i({error:!1,empty:!1}),e=i(null);function c(l){l&&(t.value=l)}function p(){const l=e.value;l&&typeof l.loadAll=="function"&&l.loadAll()}const y=i(!1);function D(l){const f=String(l&&(l.name||l.strategy_name)||"");let h="default";/趋势|trend/i.test(f)?h="trend":/价值|value/i.test(f)?h="value":/短线|short/i.test(f)&&(h="short_term"),s.evalStrategy&&(s.evalStrategy.value=h),window.ElementPlus&&ElementPlus.ElMessage&&ElementPlus.ElMessage.success("已切换为「"+(f||"综合")+"」策略，选择自选股后点击快速评估")}return{...s,trackData:d,trackLoading:z,trackError:v,trackWindows:H,fmtTrackRate:N,loadTrack:k,trackWindow:F,setTrackWindow:g,trackHitText:P,showAllAiStats:y,applyRecommendation:D,focusState:t,focusViewRef:e,onFocusLoadState:c,reloadFocus:p,positions:m,summary:S,trades:R,loading:b,loadError:j,showAddForm:r,addForm:x,addSaving:M,tradeFormVisible:B,tradeForm:W,tradeSaving:ot,portfolioTab:it,equityDays:$,equityLoading:Y,equityNote:J,equityHasData:X,loadPortfolio:nt,addPosition:ut,removePosition:Z,openTradeForm:kt,submitTrade:wt,loadTrades:pt,loadEquity:ht,fmtSigned:ct,fmtSignedPct:A,signClass:_t,riskTab:qt,riskLoading:vt,riskNote:St,riskHasData:tt,riskData:mt,riskMetricList:rt,loadRisk:ft,planVisible:Q,planLoading:G,planApplying:L,planPreview:xt,planNote:K,planForm:et,PLAN_QUICK_CAPITAL:yt,planTotals:U,money:a,setPlanCapital:o,openPlanDialog:_,previewPlan:q,applyPlan:I,networkDiff:V,networkLoading:C,networkSyncing:dt,autoSync:at,networkSummary:Tt,networkAddNames:zt,loadNetworkDiff:Ct,syncNetwork:Mt,setAutoSync:Dt}}}})();(function(){const{ref:u,computed:i,onMounted:E,onUnmounted:O,watch:s,inject:n}=Vue;window.__quantComponents=window.__quantComponents||{};const d=["买入","持有","观望","减仓","卖出"],z={买入:"is-success",持有:"is-warning",观望:"is-info",减仓:"is-danger",卖出:"is-danger"},v={强烈推荐:"is-danger",推荐:"is-success",谨慎推荐:"is-warning",中性:"is-info",观望:"is-running"},H=[{v:"pre_open",l:"盘前 09:00"},{v:"intraday_1",l:"盘中 10:30"},{v:"intraday_2",l:"盘中 14:00"},{v:"after_close",l:"盘后 20:00"}],N={pre_open:"盘前",intraday_1:"盘中",intraday_2:"盘中",after_close:"盘后"},F=[{key:"n5",label:"5 日命中"},{key:"n10",label:"10 日命中"},{key:"n20",label:"20 日命中"}];function g(k){return((window.__quantModules&&window.__quantModules.core||{}).apiFetch||window.fetch)(k).then(S=>S.json?S.json():S)}function P(){const k=new Date,w=m=>m<10?"0"+m:""+m;return k.getFullYear()+"-"+w(k.getMonth()+1)+"-"+w(k.getDate())}window.__quantComponents.FocusView={name:"qc-focus-view",emits:["load-state"],template:`
      <div>
        <!-- 今日概览卡 -->
        <div class="card mb-4">
          <div class="card-title"><qc-icon name="target" :size="14" /> 今日概览
            <span class="card-title-hint" v-if="latestNote">{{ latestNote }}</span>
            <span class="card-title-hint" v-if="baseNote">{{ baseNote }}</span>
          </div>
          <div class="flex-between mb-8">
            <div class="flex-gap-8">
              <el-date-picker v-model="curDate" type="date" size="small"
                value-format="YYYY-MM-DD" placeholder="选择日期" @change="loadAll"></el-date-picker>
              <el-radio-group v-model="session" size="small" @change="loadResults">
                <el-radio-button v-for="s in SESSIONS" :key="s.v" :value="s.v">{{ s.l }}</el-radio-button>
              </el-radio-group>
            </div>
            <div class="color-secondary">共 {{ results.total }} 只 · 按当前登记持仓派生</div>
          </div>
          <!-- V5.4.1 (R3): 5档动作分布可视化 — 堆叠条 + 图例 (主题令牌色) -->
          <div v-if="results.total > 0" class="focus-action-bar-wrap">
            <div class="focus-action-bar">
              <div v-for="a in ACTION_ORDER" :key="a"
                   class="focus-action-seg" :class="'focus-action-' + a"
                   :style="{ width: actionPct(a) }"
                   :title="a + ': ' + (results.actions[a] || 0)"></div>
            </div>
            <div class="focus-action-legend">
              <span v-for="a in ACTION_ORDER" :key="a" class="focus-action-legend-item">
                <span class="focus-action-dot" :class="'focus-action-' + a"></span>
                {{ a }} <b>{{ results.actions[a] || 0 }}</b>
              </span>
            </div>
          </div>
          <div v-else class="flex-gap-8">
            <el-tag v-for="a in ACTION_ORDER" :key="a" :type="tagType(a)" size="small" effect="light">
              <span class="qc-status-dot" :class="ACTION_DOT[a]"></span> {{ a }}: 0
            </el-tag>
          </div>
        </div>

        <!-- 当日多时点结果 -->
        <div class="card mb-4">
          <div class="card-title"><qc-icon name="bar-chart-3" :size="14" /> 当日多时点结果
            <span class="card-title-hint">时段: {{ sessionLabel }} · 点击行查看右栏详情</span>
          </div>
          <qc-state-panel v-if="loading" type="loading"></qc-state-panel>
          <div v-else-if="results.rows.length === 0" class="color-secondary">
            该日期/时段暂无评估结果（多时点评估由调度执行, 盘前 09:00 / 盘后 20:00 必做）
          </div>
          <div v-else>
            <!-- V5.19 (F6): 中栏档位分组列表 + 右栏详情工作区 (弹窗模式时仅列表全宽, 面板不渲染) -->
            <qc-detail-split :enabled="detailSplitEnabled">
            <template #list>
            <!-- V5.4.2 (FR): 按推荐档位归类 (强烈推荐→观望), 组内评分降序 — 后端 results.groups 已就绪 -->
            <template v-for="(rows, lv) in displayGroups" :key="lv">
              <div class="focus-tier-header">
                <span class="focus-tier-emoji"><span class="qc-status-dot" :class="TIER_DOT[lv] || 'is-info'"></span></span>
                <span class="focus-tier-name">{{ lv }}</span>
                <span class="color-secondary">({{ rows.length }})</span>
              </div>
              <div v-for="row in rows" :key="row.stock_code" class="focus-row"
                :class="{ 'is-active': detailSplitEnabled && stockDetail && stockDetail.stock === row.stock_code }"
                @click="openStockDetail(row.stock_code)" tabindex="0" role="button"
                @keydown.enter.prevent="openStockDetail(row.stock_code)">
                <!-- V5.15 (F5): 行结构对齐「关注」风格 — 状态点|名称(含入池徽章)|档位|评分|方向|操作 分列 -->
                <span class="focus-row-status"><span class="qc-status-dot" :class="ACTION_DOT[row.action] || 'is-info'"></span></span>
                <span class="focus-row-name">{{ row.stock_name }}
                  <span class="color-secondary">({{ row.stock_code }})</span>
                  <!-- V5.4.2 (FR): 入池状态徽标 — 新入池/在池/已出池 + 自选/持仓 -->
                  <span v-if="poolStatus[row.stock_code]" class="focus-row-badges">
                    <el-tag v-if="poolStatus[row.stock_code].source === 'both' || poolStatus[row.stock_code].source === 'watchlist'"
                      size="small" type="warning" effect="light" class="focus-badge"><qc-icon name="star" :size="14" /> 自选</el-tag>
                    <el-tag v-if="poolStatus[row.stock_code].pool_state === 'new_pool'"
                      size="small" type="success" effect="light" class="focus-badge"><qc-icon name="sparkles" :size="14" /> 新入池</el-tag>
                    <el-tag v-else-if="poolStatus[row.stock_code].pool_state === 'in_pool'"
                      size="small" type="primary" effect="light" class="focus-badge"><qc-icon name="map-pin" :size="14" /> 在池</el-tag>
                    <el-tag v-else-if="poolStatus[row.stock_code].pool_state === 'exited'"
                      size="small" type="warning" effect="light" class="focus-badge"><qc-icon name="log-out" :size="14" /> 已出池</el-tag>
                    <el-tag v-if="poolStatus[row.stock_code].holding" size="small" type="danger" effect="light" class="focus-badge">持仓</el-tag>
                  </span>
                </span>
                <span class="focus-row-tier"><el-tag :type="tagType(row.action)" size="small">{{ row.action }}</el-tag></span>
                <!-- v7.58.1 (FR-7581-U01): 评分 + 实时报价收进 .focus-row-metrics ——
                     .focus-row 是「子项显式占格」的 grid；竞价块若作直属子项会落到 28px 状态列并溢出压住评分 -->
                <span class="focus-row-metrics">
                  <span class="focus-row-score">评分 {{ fmtScore(row.total_score) }}</span>
                  <!-- v7.58 (FR-759-U10): 实时价 / 涨跌幅 / 信号 (无报价不显示, 不塌陷) -->
                  <span v-if="rtRow(row.stock_code)" class="rt-row-quote" :title="rtRowTitle(row.stock_code)">
                    <span :class="rtRow(row.stock_code).up ? 'is-up' : 'is-down'">{{ rtRow(row.stock_code).priceText }}</span>
                    <span :class="rtRow(row.stock_code).up ? 'is-up' : 'is-down'">{{ rtRow(row.stock_code).pctText }}</span>
                    <span v-if="rtRow(row.stock_code).signal" class="rt-warn-tag">{{ rtRow(row.stock_code).signal }}</span>
                  </span>
                </span>
                <span class="focus-row-dir">{{ row.direction || '震荡' }}</span>
                <!-- V5.26: 行尾圆形「打开详情」按钮已移除 —— 整行点击即打开,
                     且右栏 (qc-detail-split #pane) 默认已展示详情, 该按钮是重复入口 -->
              </div>
            </template>
            </template>
            <template #pane>
              <qc-stock-detail-dialog :embedded="true"></qc-stock-detail-dialog>
            </template>
            </qc-detail-split>
          </div>
        </div>

        <!-- 历史记录 -->
        <div class="card mb-4">
          <div class="card-title"><qc-icon name="history" :size="14" /> 历史记录 <span class="card-title-hint">当日时段分组</span></div>
          <div v-if="Object.keys(history.sessions || {}).length === 0" class="color-secondary">
            该日期暂无历史评估记录
          </div>
          <div v-else class="flex-gap-8">
            <el-tag v-for="(cnt, s) in history.sessions" :key="s" size="small" type="info">
              {{ SESSION_LABELS[s] || s }}: {{ cnt }} 只
            </el-tag>
          </div>
          <div class="mt-8">
            <div class="color-secondary mb-4">单股历史对比（不同时点/日期变化）</div>
            <div class="flex-gap-8">
              <el-input v-model="stockCode" size="small" placeholder="输入代码, 如 601985.SH"
                style="width:220px" @keyup.enter="loadStockHistory"></el-input>
              <el-button size="small" @click="loadStockHistory">查询</el-button>
            </div>
            <div v-if="stockHistory && stockHistory.length" class="mt-8">
              <div v-for="h in stockHistory" :key="h.trade_date + h.session" class="focus-row-sm">
                {{ h.trade_date }} · {{ SESSION_LABELS[h.session] || h.session }} ·
                {{ h.level || '—' }} · 评分 {{ fmtScore(h.total_score) }} ·
                {{ h.direction || '震荡' }}
                <span class="color-secondary">({{ h.model_provider }})</span>
              </div>
            </div>
          </div>
        </div>

        <!-- 效果块 -->
        <div class="card">
          <div class="card-title"><qc-icon name="trending-up" :size="14" /> 评估效果 <span class="card-title-hint">历史命中率（决策复盘）</span></div>
          <qc-state-panel v-if="trackLoading" type="loading"></qc-state-panel>
          <div v-else class="flex-gap-8">
            <el-tag v-for="w in TRACK_WINDOWS" :key="w.key" size="small" :type="rateTagType(w.key)">
              {{ w.label }}: {{ fmtRate(w.key) }}
            </el-tag>
          </div>
          <div v-if="trackNote" class="color-secondary mt-8">{{ trackNote }}</div>
        </div>
      </div>`,setup(k,{emit:w}){const m=n("qcState"),S=u(P()),R=u("after_close"),b=u({rows:[],actions:{},total:0,groups:{}}),j=u({sessions:{},total:0}),r=u(null),x=u(!1),M=u(""),B=u(!1),W=u(!1),ot=u(!1),it=u([]),$=u(""),Y=u(null),J={},X=u({});let nt=0;const ut=u(null),Z=i(function(){const a=b.value&&b.value.groups||{};return Object.keys(a).length?a:b.value&&b.value.rows&&b.value.rows.length?{全部:b.value.rows}:{}}),kt=i(function(){const a=ut.value;return!a||!a.date||a.date!==S.value?"":"已加载最近一次评估: "+a.date+" · "+(N[a.session]||a.session)}),wt=i(function(){const a=b.value&&b.value.base_date;return a?a===S.value?"评分范围: "+a+" 收盘池 + 自选":"评分范围: "+a+" 收盘池(前一交易日算好) + 自选":""});function pt(){ot.value=!W.value&&(b.value.rows||[]).length===0&&Object.keys(j.value.sessions||{}).length===0,w("load-state",{error:W.value,empty:ot.value})}function ht(a){if(a==null)return"—";const o=Number(a);return o===Math.floor(o)?String(o):o.toFixed(1)}function ct(a){const o=b.value.total||0,_=(b.value.actions||{})[a]||0;if(!o)return"0%";const q=_/o*100;return q>0&&q<4?"4%":q.toFixed(1)+"%"}function A(a){return{买入:"success",持有:"warning",观望:"info",减仓:"danger",卖出:"danger"}[a]||"info"}function _t(a){const o=r.value&&r.value.overall&&r.value.overall[a]||null;return!o||o.total===0||o.rate===null||o.rate===void 0?"info":o.rate>=60?"success":o.rate>=40?"warning":"danger"}function qt(a){const o=r.value&&r.value.overall&&r.value.overall[a]||null;return!o||o.total===0||o.rate===null||o.rate===void 0?"样本不足":o.rate.toFixed(1)+"% ("+o.total+" 样本)"}const vt=i(function(){return N[R.value]||R.value});function St(a){const o=it.value.indexOf(a);o>=0?it.value.splice(o,1):it.value.push(a)}function tt(a){if(!a||!a.raw_json)return{};if(J[a.stock_code+a.session+a.trade_date])return J[a.stock_code+a.session+a.trade_date];let o={};try{o=JSON.parse(a.raw_json)||{}}catch{o={}}return J[a.stock_code+a.session+a.trade_date]=o,o}async function mt(){try{const a=await g("/api/focus/latest"),o=a&&a.success&&a.data;o&&o.date&&(ut.value=o,S.value=o.date,o.session&&(R.value=o.session))}catch(a){console.warn("[focus] 最近一次评估解析失败:",a)}}async function rt(){B.value=!0,W.value=!1;try{const a=await g("/api/focus/results?date="+S.value+"&session="+R.value);b.value=a&&a.success&&a.data||{rows:[],actions:{},total:0,groups:{}},ft((b.value.rows||[]).map(function(o){return o.stock_code}))}catch(a){console.warn("[focus] 结果加载失败:",a),b.value={rows:[],actions:{},total:0,groups:{}},W.value=!0}finally{B.value=!1,pt()}}async function ft(a){const o=X.value||{},_=(a||[]).filter(function(C){return C&&!o[C]});if(!_.length)return;const q=++nt,I=Array.from(new Set(_)),V=function(C){return{stock_code:C,source:"none",sources:[],holding:!1,pool_state:"never",pool_history:null}};try{const C=await g("/api/focus/pool-statuses?codes="+encodeURIComponent(I.join(","))+"&date="+encodeURIComponent(S.value)),dt=C&&C.success&&C.data||{};I.forEach(function(at){o[at]=dt[at]||V(at)})}catch(C){console.warn("[focus] 批量入池状态加载失败:",C),I.forEach(function(dt){o[dt]=V(dt)})}q===nt&&(X.value=Object.assign({},o))}function Q(a){const o=m&&m.showStockDetail;if(typeof o=="function"){o(a);return}const q=(window.__quantModules&&window.__quantModules.element||{}).Message||window.ElementPlus&&window.ElementPlus.ElMessage;q&&q.info("请从其他页面打开股票详情: "+a)}async function G(){try{const a=await g("/api/focus/history?date="+S.value);j.value=a&&a.success&&a.data||{sessions:{},total:0}}catch(a){console.warn("[focus] 历史加载失败:",a),j.value={sessions:{},total:0},W.value=!0}pt()}async function L(){x.value=!0;try{const a=await g("/api/ai/track");a&&a.success&&a.data?(r.value=a.data,M.value=(a.data.note||"").replace(/^免责声明[:：]?\s*/i,"")):r.value=null}catch(a){console.warn("[focus] 效果块加载失败:",a),r.value=null,W.value=!0}finally{x.value=!1,pt()}}async function xt(){const a=($.value||"").trim();if(a){Y.value=null;try{const o=await g("/api/focus/stock/"+encodeURIComponent(a));Y.value=o&&o.success&&o.data&&o.data.rows||[]}catch(o){console.warn("[focus] 单股历史加载失败:",o),Y.value=[]}}}async function K(){await Promise.all([rt(),G(),L()])}const et=()=>window.__quantModules&&window.__quantModules.realtimeQuotesStore||null;function yt(a){const o=et(),_=o&&a?o.quote(a):null;if(!_)return null;const q=Number(_.change_pct),I=!isNaN(q),V=Number(_.price),C=o.signal(a);return{priceText:isNaN(V)?"":V.toFixed(2),pctText:I?(q>0?"+":"")+q.toFixed(2)+"%":"",up:I&&q>=0,signal:C?C.text:""}}function U(a){const o=et(),_=o&&a?o.quote(a):null;if(!_)return"";const q=_._srv||_.ts||_._at;if(!q)return"实时行情";const I=new Date(Number(q)+8*3600*1e3),V=function(C){return(C<10?"0":"")+C};return"实时行情 · 更新 "+V(I.getUTCHours())+":"+V(I.getUTCMinutes())+":"+V(I.getUTCSeconds())}return s(function(){return(b.value&&b.value.rows||[]).map(function(a){return a.stock_code}).join(",")},function(a){const o=et();if(!o)return;const _=a?a.split(","):[];_.length?o.subscribe("focus",_):o.unsubscribe("focus")},{immediate:!0}),typeof O=="function"&&O(function(){const a=et();a&&a.unsubscribe("focus")}),E(async function(){await mt(),await K()}),{curDate:S,session:R,results:b,history:j,track:r,trackLoading:x,trackNote:M,detailSplitEnabled:m.detailSplitEnabled,stockDetail:m.stockDetail,loading:B,expanded:it,stockCode:$,stockHistory:Y,SESSIONS:H,ACTION_ORDER:d,TRACK_WINDOWS:F,ACTION_DOT:z,TIER_DOT:v,SESSION_LABELS:N,displayGroups:Z,latestNote:kt,baseNote:wt,sessionLabel:vt,fmtScore:ht,tagType:A,rateTagType:_t,fmtRate:qt,toggle:St,detailOf:tt,loadResults:rt,loadHistory:G,loadTrack:L,loadStockHistory:xt,loadAll:K,poolStatus:X,openStockDetail:Q,actionPct:ct,rtRow:yt,rtRowTitle:U}}}})();(function(){const{computed:u,inject:i,onMounted:E,onUnmounted:O,watch:s}=Vue;window.__quantComponents=window.__quantComponents||{},window.__quantComponents.HistoryRecord={name:"qc-history-record",props:{item:{type:Object,required:!0},type:{type:String,default:"history"},showDims:{type:Boolean,default:!1},timeFormat:{type:String,default:"time"}},template:`
      <div class="ai-history-item border-bottom-light" :data-ctx-code="item.stock_code" :data-ctx-name="item.stock_name" :data-ctx-context="type === 'history' ? 'history' : 'chat'" :class="{'selected': isSelected}">
        <div @click.stop="toggleSelect" class="history-checkbox">
          <div class="checkbox-inner" :class="{'checked': isSelected}">{{ isSelected ? '✓' : '' }}</div>
        </div>
        <div class="history-content" @click="view">
          <div class="history-header">
            <div class="stock-info">
              <span class="stock-code">{{ item.stock_code }}</span>
              <span class="stock-name">{{ item.stock_name }}</span>
              <template v-if="type === 'history'">
                <span @click.stop="toggleWatchlist(item.stock_code, item.stock_name)" tabindex="0" role="button"
                      :aria-label="watchState.label" :title="watchState.label" class="history-star"
                      @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)"><qc-icon name="star" :size="14" :class="watchState.isWatched ? 'is-watched' : ''" /></span>
                <span v-if="evaluatedCodes.has(item.stock_code)" title="已AI评估" class="history-flag"><qc-icon name="bot" :size="14" /></span>
                <span v-if="klineLoadedCodes.has(item.stock_code)" title="已加载K线" class="history-flag"><qc-icon name="trending-up" :size="14" /></span>
              </template>
            </div>
            <span v-if="type === 'history'" class="score-badge-small" :style="{background: levelBg(item.result.level), color: levelColor(item.result.level)}">
              <span class="score-num">{{ fmtNum(item.result.total_score) }}</span>
              <span class="score-level">{{ item.result.level }}</span>
            </span>
            <span v-else class="score-badge-small chat-badge">
              <span class="score-num">{{ item.msg_count }}</span>
              <span class="score-level">条消息</span>
            </span>
          </div>
          <div class="history-footer">
            <span class="history-time"><qc-icon name="clock" :size="14" /> {{ timeText }}</span>
            <span class="history-provider"><qc-icon :name="providerIcon" :size="14" /> {{ providerText }}</span>
            <span v-if="type === 'history' && showDims" class="history-dims"><qc-icon name="flask-conical" :size="14" /> {{ dimsText }}</span>
            <!-- v7.58 (FR-759-U11): 评估历史行内实时价 / 当日涨跌 / 信号 -->
            <span v-if="rtInfo" class="rt-row-quote">
              <span :class="rtInfo.up ? 'is-up' : 'is-down'">{{ rtInfo.priceText }}</span>
              <span :class="rtInfo.up ? 'is-up' : 'is-down'">{{ rtInfo.pctText }}</span>
              <span v-if="rtInfo.signal" class="rt-warn-tag">{{ rtInfo.signal }}</span>
            </span>
          </div>
        </div>
        <div class="history-actions">
          <el-button size="small" type="danger" text @click.stop="remove" aria-label="删除记录"><qc-icon name="trash-2" :size="14" /></el-button>
        </div>
      </div>
    `,setup(n){const d=i("qcState");if(!d)return{};const z=u(()=>n.type==="history"?d.selectedHistoryIds.value.includes(n.item.id):d.selectedChatIds.value.includes(n.item.id)),v=u(()=>{const r=d.watchlistCodes.value.has(n.item.stock_code);return{icon:"star",isWatched:r,label:r?"取消收藏":"加入收藏"}}),H=u(()=>n.type==="history"?"bot":"message-circle"),N=u(()=>{var r;return n.type==="history"?((r=n.item.result)==null?void 0:r.provider)||"":n.item.first_msg||""}),F=u(()=>{var r,x;return`${((x=(r=n.item.result)==null?void 0:r.dimensions)==null?void 0:x.length)||9}维度分析`}),g=u(()=>{var x,M;const r=n.type==="history"?n.item.evaluate_time:n.item.created_at||"";return r?n.timeFormat==="datetime"?n.type==="history"?`${r.split("T")[0]} ${(r.split("T")[1]||"").split(".")[0]}`:`${r.split("T")[0]} ${((x=r.split("T")[1])==null?void 0:x.substring(0,5))||""}`:n.type==="history"?(r.split("T")[1]||"").split(".")[0]||r:((M=r.split("T")[1])==null?void 0:M.substring(0,5))||"":""});function P(){n.type==="history"?d.toggleSelectHistory(n.item.id):d.toggleSelectChat(n.item.id)}function k(){n.type==="history"?d.viewAiResult(n.item):d.viewChatSession(n.item)}async function w(){try{await ElementPlus.ElMessageBox.confirm(n.type==="history"?"确定删除这条评估记录吗？此操作不可恢复。":"确定删除这段对话吗？此操作不可恢复。","删除确认",{type:"warning",confirmButtonText:"删除",cancelButtonText:"取消"})}catch{return}n.type==="history"?d.deleteSingleHistory(n.item.id):d.deleteChatSession(n.item.id)}function m(r,x){d.toggleWatchlist(r,x)}const S=()=>window.__quantModules&&window.__quantModules.realtimeQuotesStore||null,R=()=>"history:"+(n.item.id!=null?n.item.id:n.item.stock_code),b=u(()=>{if(n.type!=="history"||!n.item.stock_code)return null;const r=S(),x=r?r.quote(n.item.stock_code):null;if(!x)return null;const M=Number(x.change_pct),B=!isNaN(M),W=Number(x.price),ot=r.signal(n.item.stock_code);return{priceText:isNaN(W)?"":W.toFixed(2),pctText:B?(M>0?"+":"")+M.toFixed(2)+"%":"",up:B&&M>=0,signal:ot?ot.text:""}});function j(){const r=S();r&&(n.type==="history"&&n.item.stock_code?r.subscribe(R(),[n.item.stock_code]):r.unsubscribe(R()))}return typeof E=="function"&&E(j),s(function(){return n.item&&n.item.stock_code},j),typeof O=="function"&&O(function(){const r=S();r&&r.unsubscribe(R())}),{isSelected:z,watchState:v,providerIcon:H,providerText:N,dimsText:F,timeText:g,rtInfo:b,toggleSelect:P,view:k,remove:w,toggleWatchlist:m,keyClick:d.keyClick,fmtNum:d.fmtNum,evaluatedCodes:d.evaluatedCodes,klineLoadedCodes:d.klineLoadedCodes,levelColor:d.levelColor,levelBg:d.levelBg}}}})()});export default Ft();
