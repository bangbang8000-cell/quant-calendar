import"./index-Ddv-hvao.js";import"./vendor-vue-C_pVD_qU.js";import"./vendor-ep-DklGHoWb.js";import"./vendor-lucide-BR0fGNY-.js";(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.researchPage=window.__quantModules.researchPage||{},window.__quantModules.researchPage.marketReview={create:function(r){const{ref:o,seqOf:y,authHeaders:$}=r,w=o([]),T=o(!1),A=o(!1),D=o(""),C=o(null),M=o(!1),E=o(!1);async function P(){const p=y("marketReviews"),g=++p.n;T.value=!0,A.value=!1;try{const _=await fetch("/api/market/reviews?limit=30",{headers:$()}).then(L=>L.json());if(g!==p.n)return;_&&_.success?w.value=Array.isArray(_.data)?_.data:[]:A.value=!0}catch(_){console.error("[market-review] 复盘列表加载失败:",_),A.value=!0}finally{T.value=!1}}function j(p){D.value=p,O(p)}function W(p){D.value===p?ae():j(p)}function U(p){return p==null||isNaN(Number(p))?"—":(Number(p)>=0?"+":"")+Number(p).toFixed(2)+"%"}function te(p){return p==null||isNaN(Number(p))?"—":Number(p).toFixed(2)}function ae(){D.value="",C.value=null,E.value=!1}async function O(p){const g=y("marketReviewDetail"),_=++g.n;M.value=!0,E.value=!1,C.value=null;try{const L=p?"/api/market/review?date="+encodeURIComponent(p):"/api/market/review",F=await fetch(L,{headers:$()}).then(q=>q.json());if(_!==g.n)return;F&&F.success?C.value=F.data:E.value=!0}catch(L){console.error("[market-review] 复盘详情加载失败:",L),E.value=!0}finally{M.value=!1}}function X(p){return p>0?"up":p<0?"down":"flat"}function K(p){return p==null||isNaN(Number(p))?"—":(p>0?"+":"")+Number(p).toFixed(2)+"%"}function B(p){const g={indexes:"指数",sectors:"板块",moneyflow:"资金",sentiment:"情绪"};return Object.entries(p||{}).map(function(_){const L=_[0],F=_[1],q=!F||F==="unavailable"||F==="数据不可达";return{label:g[L]||L,value:q?"数据不可达":F,unavailable:q}})}return{marketReviews:w,marketReviewLoading:T,marketReviewError:A,selectedReviewDate:D,marketReviewDetail:C,marketReviewDetailLoading:M,marketReviewDetailError:E,loadMarketReviews:P,openMarketReview:j,toggleMarketReviewDate:W,backToMarketReviewList:ae,loadMarketReviewDetail:O,marketReviewChgClass:X,marketReviewChgText:K,marketReviewSrcEntries:B,fmtPct:U,fmtEmotion:te}}}})();(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.researchPage=window.__quantModules.researchPage||{},window.__quantModules.researchPage.factor={create:function(r){const{ref:o,seqOf:y,withAuth:$,authHeaders:w,activeStrategyId:T,paramValues:A,activeStrategy:D,lastRunSymbols:C}=r,M=window.__quantModules&&window.__quantModules.i18n||{},E=typeof M.t=="function"?M.t:function(a){return String(a)};function P(){return window.__quantModules&&window.__quantModules.researchJobs||null}const j=o("mom20"),W=o(!1),U=o(!1),te=o(null),ae=o(null),O=o(null),X=o(!1),K=o(!1),B=o(!1),p=o(!1),g=[{name:"mom20",category:"technical"},{name:"pe",category:"valuation"},{name:"pb",category:"valuation"},{name:"turnover20",category:"sentiment"},{name:"capital_flow",category:"capital"}],_={technical:"技术类",valuation:"估值类",sentiment:"情绪类",capital:"资金类",fundamental:"基本面类",score:"综合评分",composite:"综合评分"},L=[{key:"topn",label:"选股数梯度",grid:'{"top_n":[10,20,30,50]}'},{key:"topn_cycle",label:"选股数×调仓周期",grid:'{"top_n":[10,20,30],"rebalance_cycle":[5,10,20]}'},{key:"topn_st",label:"选股数×剔除ST",grid:'{"top_n":[10,20,30],"st_filter":[true,false]}'}];function F(a){const i=L.find(function(s){return s.key===a});i&&(de.value=i.grid)}function q(){const a={};return O.value&&O.value.length===2&&(a.start_date=O.value[0],a.end_date=O.value[1]),a}let J=null,I=null;function z(a){const i=window.__quantModules&&window.__quantModules.charts&&typeof window.__quantModules.charts.ensureEcharts=="function"?window.__quantModules.charts.ensureEcharts:null;if(i)i().then(a).catch(function(){try{a()}catch{}});else try{a()}catch(s){console.error("[factor] echarts 渲染失败",s)}}function Z(){return window.__quantModules&&window.__quantModules.echartsTheme&&typeof window.__quantModules.echartsTheme.getEChartsTheme=="function"?window.__quantModules.echartsTheme.getEChartsTheme():{}}function oe(a){if(!a)return[];let i=[];return Array.isArray(a)&&a.length&&typeof a[0]=="number"?i=a.map(function(s,d){return["S"+(d+1),s]}):Array.isArray(a)?i=a.map(function(s){return[s.date||s[0],s.value!=null?s.value:s[1]]}):typeof a=="object"&&(i=Object.keys(a).map(function(s){return[s,a[s]]})),i.filter(function(s){return s[0]!=null&&s[1]!=null&&!isNaN(Number(s[1]))}).sort(function(s,d){return String(s[0]).localeCompare(String(d[0]))})}function se(){const a=document.getElementById("factorIcChart"),i=te.value;if(!a||!i)return;const s=oe(i.ic_series);s.length&&z(function(){J&&(J.dispose(),J=null),J=echarts.init(a),J.setOption(Z());const d=getComputedStyle(document.documentElement).getPropertyValue("--text-tertiary").trim()||"#999";J.setOption({tooltip:{trigger:"axis",valueFormatter:function(m){return Number(m).toFixed(4)}},grid:{left:56,right:16,top:24,bottom:40},xAxis:{type:"category",data:s.map(function(m){return m[0]}),boundaryGap:!1},yAxis:{type:"value",scale:!0,axisLabel:{formatter:function(m){return Number(m).toFixed(2)}}},dataZoom:[{type:"inside"}],series:[{name:"Rank IC",type:"line",data:s.map(function(m){return Number(m[1])}),smooth:!1,symbol:"circle",symbolSize:4,lineStyle:{width:1.5,color:"#6366f1"},markLine:{silent:!0,symbol:"none",label:{show:!1},lineStyle:{type:"dashed",color:d},data:[{yAxis:0}]}}]})})}function fe(){const a=document.getElementById("factorLayerChart"),i=ae.value;!a||!i||!Array.isArray(i.layers)||!i.layers.length||z(function(){I&&(I.dispose(),I=null),I=echarts.init(a),I.setOption(Z()),I.setOption({tooltip:{trigger:"axis",valueFormatter:function(s){return Number(s).toFixed(2)+"%"}},grid:{left:56,right:16,top:24,bottom:40},xAxis:{type:"category",data:i.layers.map(function(s){return"层 "+s.layer})},yAxis:{type:"value",axisLabel:{formatter:function(s){return s+"%"}}},series:[{name:"分层累计收益",type:"bar",data:i.layers.map(function(s){return{value:Number(s.return),itemStyle:{color:Number(s.return)>=0?"#c23b3b":"#2e8b57"}}}),barMaxWidth:48,label:{show:!0,position:"top",formatter:function(s){return Number(s.value).toFixed(2)+"%"}}}]})})}const de=o('{"top_n":[10,20,30]}'),re=o(null),V=o(""),le=o(!1),N=o(null);async function he(){if(!T.value){ElementPlus.ElMessage.warning("请先选择策略");return}let a;try{a=JSON.parse(de.value)}catch{ElementPlus.ElMessage.error("网格 JSON 格式错误");return}if(!a||Object.keys(a).length===0){ElementPlus.ElMessage.warning("网格不能为空");return}const i=P();if(!i){V.value="任务客户端未加载, 请刷新页面";return}le.value=!0,re.value=null,V.value="",p.value=!1;try{const s=await i.run("sweep",Object.assign({sid:T.value,param_grid:a},q()),function(d,m){V.value=m||"扫描中 "+d+"%"});s&&Array.isArray(s.results)?(re.value=s.results,V.value="完成 "+s.count+" 组",p.value=!!s.data_degraded,N.value=s.param_stability||null):V.value=s&&s.detail||"扫描失败"}catch(s){console.error("[sweep]",s),V.value=s.cancelled?"已取消":"扫描失败: "+s.message}finally{le.value=!1}}async function ue(){const a=y("factorIc"),i=++a.n,s=P();if(!s){ElementPlus.ElMessage.error("任务客户端未加载, 请刷新页面");return}W.value=!0,X.value=!1;try{const d=await s.run("factor_ic",Object.assign({sid:T.value||"multi_factor",factor_key:j.value,params:A.value||{}},q()));if(i!==a.n)return;const m=d&&d.report?d.report.n1||{}:{};te.value=m,X.value=!!(d&&d.data_degraded),Vue.nextTick(function(){se()})}catch(d){console.error("[research] 因子IC分析失败:",d),ElementPlus.ElMessage.error(E("msg.factorIcFailed",{msg:d.message}))}finally{W.value=!1}}async function Q(){const a=y("factorLayer"),i=++a.n,s=P();if(!s){ElementPlus.ElMessage.error("任务客户端未加载, 请刷新页面");return}U.value=!0,K.value=!1;try{const d=await s.run("factor_layer",Object.assign({sid:T.value||"multi_factor",factor_key:j.value,params:A.value||{}},q()));if(i!==a.n)return;d&&d.layers?(ae.value=d,K.value=!!d.data_degraded,Vue.nextTick(function(){fe()})):ElementPlus.ElMessage.warning(E("msg.layerBacktest",{msg:d.message||E("msg.noData")}))}catch(d){console.error("[research] 分层回测失败:",d),ElementPlus.ElMessage.error(E("msg.layerBacktestFailed",{msg:d.message}))}finally{U.value=!1}}const ve=o(null),ge=o(!1);async function Re(){const a=y("factorDetail"),i=++a.n,s=P();if(!s){ElementPlus.ElMessage.error("任务客户端未加载, 请刷新页面");return}ge.value=!0,ve.value=null,B.value=!1;try{const d=await s.run("factor_detail",Object.assign({sid:T.value||"multi_factor",factor_key:j.value,params:A.value||{}},q()));if(i!==a.n)return;d&&d.detail?(ve.value=d.detail,B.value=!!d.data_degraded):ElementPlus.ElMessage.warning(E("msg.factorDetail",{msg:d.message||E("msg.noData")}))}catch(d){console.error("[research] 因子详情失败:",d),ElementPlus.ElMessage.error(E("msg.factorDetailFailed",{msg:d.message}))}finally{ge.value=!1}}const me={technical:"技术面",moneyflow:"资金面",fundamental:"基本面",sector:"板块",event:"事件"},ee=o(Object.keys(me)),Se=o(null),G=o(""),ye=o({technical:null,moneyflow:null,fundamental:null,sector:null,event:null}),Me=o(!1),we=o(""),_e=o(!1),l=o(""),n=o(null),v=o(10),f=o(!1),u=o("");function b(a){a&&(G.value=String(a))}async function h(){const a=String(G.value||"").trim();if(!(!a||f.value)){f.value=!0,u.value="";try{const i=await fetch("/api/strategies/scores/auto?stock_code="+encodeURIComponent(a),{headers:w()}).then(function(s){return s.json()});if(i&&i.estimates){let s=0;Object.keys(i.estimates).forEach(function(m){const k=i.estimates[m];k!=null&&(ye.value[m]=k,s+=1)});const d=(i.unknown_dims||[]).length;u.value=s>0?"已自动预估 "+s+" 个维度"+(d?", "+d+" 个维度数据不可得保持 unknown":""):"数据不可得, 无法自动预估(请手动填写或稍后重试)",s>0?ElementPlus.ElMessage.success(u.value):ElementPlus.ElMessage.warning(u.value)}else u.value=i&&i.detail||"自动预估失败",ElementPlus.ElMessage.error(u.value)}catch(i){console.error("[score] 自动预估失败",i),u.value="自动预估失败: "+(i.message||i),ElementPlus.ElMessage.error(u.value)}finally{f.value=!1}}}function Y(a){return me[a]||a}async function H(){try{const a=await fetch("/api/strategies/scores/config",{headers:w()}).then(function(i){return i.json()});if(a&&Array.isArray(a.dimensions)&&a.dimensions.length){ee.value=a.dimensions.slice();const i={};a.dimensions.forEach(function(s){i[s]=null}),ye.value=i}a&&a.default_weights&&(Se.value=a.default_weights)}catch(a){console.warn("[score] 评分配置不可用, 使用本地兜底维度",a)}}async function Fe(){_e.value=!0,l.value="",n.value=null;try{const a={};ee.value.forEach(function(d){const m=ye.value[d];a[d]=m===""||m===null||m===void 0||isNaN(Number(m))?null:Number(m)});const i={stock_code:String(G.value||"").trim(),dimension_scores:a,veto:!!Me.value,veto_reason:we.value||""};v.value&&(i.top_n=Number(v.value));const s=await fetch("/api/strategies/scores/calculate",{method:"POST",headers:w(),body:JSON.stringify(i)}).then(function(d){return d.json()});s&&s.total_score!==void 0&&s.total_score!==null?n.value=s:l.value=s&&s.detail||"评分失败"}catch(a){console.error("[score] 评分失败",a),l.value="评分失败: "+a.message}finally{_e.value=!1}}const Oe=60,Ve=44;function ze(a,i,s){const d=(-90+360/Math.max(i,1)*a)*Math.PI/180,m=Ve*Math.max(0,Math.min(1,s));return[(Oe+m*Math.cos(d)).toFixed(1),(Oe+m*Math.sin(d)).toFixed(1)]}function He(){const a=ee.value||[],i=a.length||1;return a.map(function(s,d){const m=ze(d,i,1),k=ze(d,i,1.18);return{key:s,label:Y(s),x:m[0],y:m[1],lx:k[0],ly:k[1]}})}function Je(){const a=n.value;if(!a||!a.dimensions)return"";const i=ee.value||[],s=i.length||1;return i.map(function(d,m){const k=a.dimensions[d]||{},Ue=k.score===null||k.score===void 0?0:Number(k.score);return ze(m,s,Ue/100).join(",")}).join(" ")}function Le(){const a=n.value;return!a||!a.dimensions?[]:(ee.value||[]).map(function(i){const s=a.dimensions[i]||{};return{key:i,label:Y(i),score:s.score,weight:s.weight,weighted:s.weighted_score,status:s.status||"ok"}})}function Ee(){const a=n.value;if(!a){ElementPlus.ElMessage.warning("请先计算评分");return}const i=["维度,分数,权重,加权分"];if(Le().forEach(function(k){i.push([k.label,k.score===null||k.score===void 0?"unknown":k.score,k.weight==null?"":k.weight,k.weighted===null||k.weighted===void 0?"":k.weighted].join(","))}),i.push(""),i.push(["总分",a.total_score,"等级",a.level].join(",")),i.push(["一票否决",a.veto_flag?"是":"否",a.veto_reason||"",""].join(",")),a.missing_dimensions&&a.missing_dimensions.length&&i.push(["缺失维度",a.missing_dimensions.join("|"),"",""].join(",")),a.top_n_suggestion){const k=Object.keys(a.top_n_suggestion);i.push(["TopN 建议",k.join("|"),"",""].join(","))}const s=new Blob(["\uFEFF"+i.join(`
`)],{type:"text/csv;charset=utf-8"}),d=URL.createObjectURL(s),m=document.createElement("a");m.href=d,m.download="score-"+(String(G.value||"").trim()||"stock")+".csv",m.click(),URL.revokeObjectURL(d)}function Pe(){const a=D&&D.value&&D.value.factor_specs||null,i=(a&&a.length?a:g).slice();return i.some(function(s){return s.name==="composite_score"})||i.push({name:"composite_score",category:"score",label:"综合评分"}),i}window.Vue&&typeof window.Vue.watch=="function"&&T&&window.Vue.watch(T,function(){const a=Pe().map(function(i){return i.name});a.length&&a.indexOf(j.value)<0&&(j.value=a[0])});function $e(){const a=Pe(),i=[],s={};return a.forEach(function(d){const m=d.category||"other";m in s||(s[m]={category:m,label:_[m]||m,items:[]},i.push(s[m])),s[m].items.push(d)}),i}return{factorKey:j,factorIcLoading:W,factorLayerLoading:U,factorIcReport:te,factorLayerResult:ae,factorOptions:g,runFactorIc:ue,runFactorLayer:Q,factorDetail:ve,factorDetailLoading:ge,runFactorDetail:Re,sweepGrid:de,sweepResult:re,sweepMessage:V,sweepLoading:le,sweepStability:N,runSweep:he,factorRange:O,factorIcDegraded:X,factorLayerDegraded:K,factorDetailDegraded:B,sweepDegraded:p,factorGroupedOptions:$e,applySweepTemplate:F,renderFactorIcChart:se,renderFactorLayerChart:fe,scoreCode:G,scoreDims:ye,scoreConfigDims:ee,scoreWeights:Se,scoreVeto:Me,scoreVetoReason:we,scoreAutoLoading:f,scoreAutoMsg:u,prefillFromRun:b,autoEstimateDims:h,scoreLoading:_e,scoreError:l,scoreResult:n,scoreTopN:v,scoreDimLabel:Y,scoreDimRows:Le,scoreRadarAxes:He,scoreRadarPolygon:Je,loadScoreConfig:H,runScore:Fe,exportScore:Ee,factorSelectOptions:Pe}}}})();(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.researchPage=window.__quantModules.researchPage||{},window.__quantModules.researchPage.history={create:function(r){const{seqOf:o,state:y,workbenchTab:$}=r,w=Vue.ref([]),T=Vue.ref(!1),A=Vue.ref(!1),D=Vue.ref(""),C=Vue.ref([]),M=Vue.ref(""),E=Vue.ref([]),P=Vue.ref(!1),j=Vue.ref(!1),W=Vue.ref([]),U=Vue.ref(!1),te={factor_ic:"因子IC",layer:"分层",sweep:"扫描",backtest:"回测",stability:"稳定性",timing_matrix:"择时矩阵",timing:"择时",market_state:"市场状态",score:"评分",pattern_strategy:"形态策略",pattern_match:"形态匹配"};function ae(l){return te[l]||l||"—"}function O(l){if(!l)return"—";const n=l.subject_names||{},v=l.subject_codes||[];if(v.length){const f=v.slice(0,3).map(function(u){return u+(n[u]?" "+n[u]:" —")});return v.length>3&&f.push("等 "+v.length+" 只"),f.join("、")}return l.subject||"—"}function X(l){y&&y.navigateTo&&y.navigateTo("shortterm",l)}function K(){y.currentSubPage.value="research-history",B()}async function B(){const l=o("researchHistory"),n=++l.n;T.value=!0,A.value=!1;try{const v=window.__quantModules&&window.__quantModules.core||{},f=typeof v.authHeaders=="function"?v.authHeaders():{},u=D.value?"?type="+encodeURIComponent(D.value):"",b=await fetch("/api/strategies/research-history"+u,{headers:f}).then(function(h){return h.json()});if(n!==l.n)return;w.value=b&&b.items||[]}catch(v){console.error("[research-history] 加载失败:",v),A.value=!0}finally{T.value=!1}}async function p(){const l=o("researchExport"),n=++l.n;j.value=!0;try{const v=window.__quantModules&&window.__quantModules.core||{},f=typeof v.authHeaders=="function"?v.authHeaders():{},u=D.value?"?type="+encodeURIComponent(D.value):"",b=await fetch("/api/strategies/research-history/export"+u,{headers:f});if(!b.ok)throw new Error("HTTP "+b.status);const h=await b.blob();if(n!==l.n)return;const Y=URL.createObjectURL(h),H=document.createElement("a");H.href=Y,H.download="research_history.csv",document.body.appendChild(H),H.click(),document.body.removeChild(H),URL.revokeObjectURL(Y)}catch(v){console.error("[research-history] 导出失败:",v)}finally{j.value=!1}}function g(l){const n=C.value.indexOf(l);n>=0?C.value.splice(n,1):C.value.length<10&&C.value.push(l)}function _(l){M.value=M.value===l?"":l}async function L(){const l=o("researchCompare"),n=++l.n,v=C.value;if(!(v.length<2)){P.value=!0;try{const f=window.__quantModules&&window.__quantModules.core||{},u=typeof f.authHeaders=="function"?f.authHeaders():{},b=await fetch("/api/strategies/research-history/compare",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},u),body:JSON.stringify({ids:v})}).then(function(h){return h.json()});if(n!==l.n)return;E.value=b&&b.items||[]}catch(f){console.error("[research-history] 对比失败:",f)}finally{P.value=!1}}}async function F(l){try{await window.ElementPlus.ElMessageBox.confirm("确定删除该条实验记录？删除后不可恢复。","确认删除",{type:"warning"})}catch{return}try{const n=window.__quantModules&&window.__quantModules.core||{},v=typeof n.authHeaders=="function"?n.authHeaders():{},f=await fetch("/api/strategies/research-history/"+l,{method:"DELETE",headers:v}).then(function(u){return u.json()});if(f&&f.deleted){w.value=w.value.filter(function(b){return b.id!==l});const u=C.value.indexOf(l);u>=0&&C.value.splice(u,1)}}catch(n){console.error("[research-history] 删除失败:",n)}}const q=Vue.ref([]),J=Vue.ref(!1),I=Vue.ref(!1),z=Vue.ref([]),Z=Vue.ref(!1);function oe(){const l=window.__quantModules&&window.__quantModules.core||{};return typeof l.authHeaders=="function"?l.authHeaders():{}}async function se(l){const n=l||y&&y.activeStrategyId&&y.activeStrategyId.value||"";if(!n){q.value=[],z.value=[];return}const v=o("smBtRecords"),f=++v.n;J.value=!0,I.value=!1;try{const u=await fetch("/api/backtest/history?days=0&limit=100&sid="+encodeURIComponent(n),{headers:oe()}).then(function(h){return h.json()});if(f!==v.n)return;q.value=u&&u.data||[];const b=q.value.filter(function(h){return h.id&&!h.legacy}).map(function(h){return h.id});z.value=z.value.filter(function(h){return b.indexOf(h)>=0})}catch(u){if(f!==v.n)return;console.error("[strategy-manage] 回测记录加载失败:",u),I.value=!0}finally{J.value=!1}}function fe(l){if(!l)return;const n=z.value.indexOf(l);n>=0?z.value.splice(n,1):z.value.push(l)}function de(l){z.value=l?q.value.filter(function(n){return n.id&&!n.legacy}).map(function(n){return n.id}):[]}async function re(l){const n=window.ElementPlus||{};if(!n.ElMessageBox)return!1;try{return await n.ElMessageBox.confirm(l,"确认删除",{type:"warning"}),!0}catch{return!1}}function V(l){const n=window.ElementPlus||{};n.ElMessage&&n.ElMessage.error&&n.ElMessage.error(l)}async function le(l){if(!(!l||!l.id||l.legacy)&&await re("确定删除该条回测结果？删除后不可恢复。"))try{const n=await fetch("/api/strategies/research-history/"+encodeURIComponent(l.id),{method:"DELETE",headers:oe()}).then(function(v){return v.json()});if(!n||!n.deleted)throw new Error(n&&n.detail||"删除失败");await se(),await B()}catch(n){console.error("[strategy-manage] 删除回测记录失败:",n),V("删除失败: "+n.message)}}async function N(){const l=(z.value||[]).slice(0,50);if(l.length&&await re("确定删除选中的 "+l.length+" 条回测结果？删除后不可恢复。"))try{if(!await fetch("/api/strategies/research-history/batch-delete",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},oe()),body:JSON.stringify({ids:l})}).then(function(v){return v.json()}))throw new Error("删除失败");z.value=[],Z.value=!1,await se(),await B()}catch(n){console.error("[strategy-manage] 批量删除回测记录失败:",n),V("批量删除失败: "+n.message)}}async function he(){U.value=!0;try{const l=window.__quantModules&&window.__quantModules.core||{},n=typeof l.authHeaders=="function"?l.authHeaders():{},v=await fetch("/api/strategies/research-history?limit=200",{headers:n}).then(function(b){return b.json()}),f=v&&v.items||[],u={};f.forEach(function(b){if(b.type!=="backtest")return;const h=b.subject||"";(!u[h]||String(b.created_at)>String(u[h].created_at))&&(u[h]=b)}),W.value=Object.keys(u).map(function(b){const h=u[b].summary||{};return{sid:b,ts:u[b].created_at,annual_return:h.annual_return,max_drawdown:h.max_drawdown,sharpe_ratio:h.sharpe_ratio,win_rate:h.win_rate}})}catch(l){console.error("[overview-compare] 加载失败:",l)}finally{U.value=!1}}const ue=Vue.ref([]),Q=Vue.ref(!1),ve=Vue.ref(""),ge=Vue.ref(!1),Re=Vue.ref(""),me=Vue.ref("recent"),ee=Vue.ref(!1);async function Se(l){if(!(ue.value.length&&!l)){Q.value=!0,ve.value="";try{const n=window.__quantModules&&window.__quantModules.core||{},v=typeof n.authHeaders=="function"?n.authHeaders():{},f=await fetch("/api/strategies/overview",{headers:v});if(!f.ok)throw new Error("HTTP "+f.status);const u=await f.json();ue.value=u&&u.items||[],ge.value=!!(u&&u.degraded)}catch(n){ve.value=String(n&&n.message?n.message:n)}finally{Q.value=!1}}}function G(l){const n=Number(l);return isFinite(n)?n:null}const ye=Vue.computed(function(){var l=(Re.value||"").trim().toLowerCase(),n=ue.value.filter(function(f){return ee.value&&!f.enabled?!1:l?(String(f.name)+" "+String(f.id)+" "+String(f.id_cn)).toLowerCase().indexOf(l)>=0:!0}),v=me.value;return n=n.slice().sort(function(f,u){if(v==="return"){var b=G(f.last_backtest&&f.last_backtest.annual_return),h=G(u.last_backtest&&u.last_backtest.annual_return);return b===null&&h===null?0:b===null?1:h===null?-1:h-b}if(v==="holdings")return(G(u.holdings_count)||0)-(G(f.holdings_count)||0);var Y=f.last_run&&f.last_run.started_at||"",H=u.last_run&&u.last_run.started_at||"";return!Y&&!H?0:Y?H&&String(H)>String(Y)?1:-1:1}),n});function Me(l){if(!l)return"—";var n=l.last_run&&l.last_run.status;return n==="running"?"运行中":n==="failed"?"上次失败":l.enabled?"正常":"未纳管"}function we(l){l&&(y.activeStrategyId&&(y.activeStrategyId.value=l),$&&($.value="manage"),y.currentSubPage.value="strategy-workbench")}function _e(l){l&&($&&($.value="backtest"),y.currentSubPage.value="strategy-workbench",y.activeStrategyId&&(y.activeStrategyId.value=l),y.backtestStrategy&&(y.backtestStrategy.value=l),y.backtestSelected&&(y.backtestSelected.value=[l]),y.setBacktestMonths&&y.setBacktestMonths(18))}return{researchHistory:w,researchHistoryLoading:T,researchHistoryError:A,researchHistoryType:D,researchHistorySelected:C,researchDetailId:M,researchCompareRows:E,researchCompareLoading:P,researchExportLoading:j,researchTypeLabel:ae,researchSubjectLabel:O,goShortterm:X,openResearchHistory:K,loadResearchHistory:B,exportResearchHistory:p,toggleResearchSelect:g,toggleResearchDetail:_,runResearchCompare:L,deleteResearchHistory:F,smBtRows:q,smBtLoading:J,smBtError:I,smBtSelected:z,smBtAllSelected:Z,loadSmBtRecords:se,toggleSmBtSelect:fe,toggleSmBtSelectAll:de,deleteSmBtRecord:le,batchDeleteSmBtRecords:N,overviewCompareRows:W,overviewCompareLoading:U,loadOverviewCompare:he,goBacktestFor:_e,strategyOverview:ue,strategyOverviewLoading:Q,strategyOverviewError:ve,strategyOverviewDegraded:ge,overviewKeyword:Re,overviewSortKey:me,overviewOnlyEnabled:ee,strategyCardRows:ye,loadStrategyOverview:Se,strategyStatusText:Me,openStrategyManageFor:we}}}})();(function(){window.__quantComponents=window.__quantComponents||{},window.__quantComponents.StrategyBoard={name:"qc-strategy-board",props:{rows:{type:Array,default:()=>[]},loading:{type:Boolean,default:!1},error:{type:String,default:""},keyword:{type:String,default:""},sortKey:{type:String,default:"recent"},onlyEnabled:{type:Boolean,default:!1},degraded:{type:Boolean,default:!1},selectable:{type:Boolean,default:!1},selected:{type:Array,default:()=>[]}},emits:["update:keyword","update:sortKey","update:onlyEnabled","update:selected","backtest","detail","retry"],computed:{summaryText(){const r=this.rows.length,o=this.rows.filter(w=>w.last_backtest).length,y=(this.selected||[]).length,$=`共 ${r} 个策略 · 已有回测记录 ${o} 个 · 点「回测」直接带入默认 18 个月/100 万`;return this.selectable?`${$} · 已勾选 ${y} 个（可全选后一键批量回测）`:$},allSelected(){return this.rows.length>0&&this.rows.every(r=>(this.selected||[]).indexOf(r.id)>=0)}},methods:{toggleOne(r){const o=(this.selected||[]).slice(),y=o.indexOf(r);y>=0?o.splice(y,1):o.push(r),this.$emit("update:selected",o)},toggleAll(r){this.$emit("update:selected",r?this.rows.map(o=>o.id):[])},fmtPct(r){const o=Number(r);return r==null||!isFinite(o)?"—":o.toFixed(2)+"%"},fmtNum(r){const o=Number(r);return r==null||!isFinite(o)?"—":o.toFixed(2)},statusClass(r){const o=r&&r.last_run&&r.last_run.status;return o==="running"?"is-running":o==="failed"?"is-failed":r&&!r.enabled?"is-idle":"is-ok"},statusText(r){const o=r&&r.last_run&&r.last_run.status;return o==="running"?"运行中":o==="failed"?"上次失败":r&&!r.enabled?"未纳管":"正常"},lastRunText(r){const o=r&&r.last_run&&(r.last_run.finished_at||r.last_run.started_at);return o?String(o).replace("T"," ").slice(0,16):"从未运行"},pnlClass(r){if(r==null||r==="")return"";const o=Number(r);return isFinite(o)?o>=0?"is-rise":"is-fall":""}},template:`
    <div class="qc-strategy-board">
      <div class="qc-sb-head">
        <div class="qc-sb-title"><qc-icon name="layers" :size="16" /> 策略工作台</div>
        <div class="qc-sb-tools">
          <el-input class="w-200" size="small" clearable :model-value="keyword" placeholder="搜索策略名 / id"
                    @update:model-value="$emit('update:keyword', $event)"></el-input>
          <el-select class="w-select-sm" size="small" :model-value="sortKey" @update:model-value="$emit('update:sortKey', $event)">
            <el-option value="recent" label="按最近运行"></el-option>
            <el-option value="return" label="按年化收益"></el-option>
            <el-option value="holdings" label="按选股数"></el-option>
          </el-select>
          <el-checkbox :model-value="onlyEnabled" @update:model-value="$emit('update:onlyEnabled', $event)">仅看已纳管</el-checkbox>
          <el-button size="small" @click="$emit('retry')"><qc-icon name="refresh" :size="14" /> 刷新</el-button>
        </div>
      </div>
      <div class="qc-sb-note">{{ summaryText }}</div>
      <div v-if="degraded" class="qc-sb-warn" role="status">
        <qc-icon name="alert-triangle" :size="14" /> 运行历史不可达，最近运行与收益列可能为空（策略定义与纳管状态仍准确）
      </div>
      <qc-state-panel v-if="loading" type="loading"></qc-state-panel>
      <qc-state-panel v-else-if="error" type="error" title="策略列表加载失败" :desc="error" @retry="$emit('retry')"></qc-state-panel>
      <div v-else-if="!rows.length" class="text-sm-tertiary">没有匹配的策略。清空搜索条件或到「全新创建」新建一个。</div>
      <div v-else class="qc-sb-scroll">
      <table class="qr-compare-table qc-sb-table">
        <thead>
          <tr>
            <th v-if="selectable" class="qc-sb-col-sel">
              <el-checkbox :model-value="allSelected" aria-label="全选策略"
                           @update:model-value="toggleAll"></el-checkbox>
            </th>
            <th class="qc-sb-col-name">策略</th>
            <th>状态</th>
            <th>最近运行</th>
            <th class="qc-sb-col-num">选股数</th>
            <th class="qc-sb-col-num">年化</th>
            <th class="qc-sb-col-num">回撤</th>
            <th class="qc-sb-col-num">夏普</th>
            <th class="qc-sb-col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="r in rows" :key="r.id" :data-sid="r.id">
            <td v-if="selectable" class="qc-sb-col-sel">
              <el-checkbox :model-value="selected.indexOf(r.id) >= 0"
                           @update:model-value="toggleOne(r.id)"></el-checkbox>
            </td>
            <td class="qc-sb-col-name">
              <div class="qc-sb-name">{{ r.name }}</div>
              <div class="qc-sb-id">{{ r.id }}<span v-if="r.version"> · v{{ r.version }}</span></div>
            </td>
            <td><span class="qc-sb-status" :class="statusClass(r)">{{ statusText(r) }}</span></td>
            <td class="text-sm-tertiary">{{ lastRunText(r) }}<span v-if="r.run_count_30d"> · 30日 {{ r.run_count_30d }} 次</span></td>
            <td class="qc-sb-col-num">{{ r.holdings_count || 0 }}</td>
            <td class="qc-sb-col-num" :class="pnlClass(r.last_backtest && r.last_backtest.annual_return)">{{ r.last_backtest ? fmtPct(r.last_backtest.annual_return) : '—' }}</td>
            <td class="qc-sb-col-num" :class="pnlClass(r.last_backtest && r.last_backtest.max_drawdown)">{{ r.last_backtest ? fmtPct(r.last_backtest.max_drawdown) : '—' }}</td>
            <td class="qc-sb-col-num">{{ r.last_backtest ? fmtNum(r.last_backtest.sharpe_ratio) : '—' }}</td>
            <td class="qc-sb-col-ops">
              <el-button size="small" type="primary" plain @click="$emit('backtest', r.id)">回测</el-button>
              <el-button size="small" @click="$emit('detail', r.id)">明细</el-button>
            </td>
          </tr>
        </tbody>
      </table>
      </div>
    </div>
    `}})();window.__quantModules=window.__quantModules||{};window.__quantModules.researchPage=window.__quantModules.researchPage||{};window.__quantModules.researchPage.part1=`
                <!-- V5.2.3: 市场复盘移入短线复盘 → 本组件在 shortterm 下也渲染该子页 (V6.9.1-fix: 异动扫描已删除) -->
                <div key="research">
                    <!-- V6.9.4 (FIX): 根 v-if currentPage 判断在组件内为死值导致整页空白 — 移除, 子页由 currentSubPage 控制 -->
                    <!-- V6.9.3 (F11.2): 策略研究菜单恒显 — 移除 researchMenuEnabled 占位分支 -->
                    <!-- V4.9 (P2): 研究概览子页 -->
                    <div v-if="currentSubPage === 'research-overview'" class="card">
                        <qc-page-head icon="bar-chart-3" title="资产总览"></qc-page-head>
                        <!-- 6.3.1 (T-6.3.1.3): 四态统一 — 加载/错误/空态收敛到 qc-state-panel -->
                        <qc-state-panel v-if="strategiesLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="strategiesError" type="error" :title="strategiesErrorText || t('state.strategiesError')" :desc="t('state.descService')" @retry="loadStrategies"></qc-state-panel>
                        <qc-state-panel v-else-if="strategies.length === 0 && variants.length === 0 && customs.length === 0" type="empty" icon="flask-conical" :title="t('state.emptyStrategyResearch')" :desc="t('state.descEmptyStrategyResearch')" action-text="去策略管理" action-key="go_strategy"></qc-state-panel>
                        <template v-else>
                        <!-- 快速入口网格 -->
                        <div class="dashboard-grid">
                            <div class="stat-card clickable" @click="currentSubPage = 'quant-research'">
                                <div class="stat-icon"><qc-icon name="flask-conical" :size="18" /></div>
                                <div class="stat-content">
                                    <div class="stat-value">{{ strategies.length }}</div>
                                    <div class="stat-label">策略总数</div>
                                </div>
                            </div>
                            <div class="stat-card clickable" @click="openStrategyManage('template')">
                                <div class="stat-icon"><qc-icon name="pencil" :size="18" /></div>
                                <div class="stat-content">
                                    <div class="stat-value">{{ variants.length }}</div>
                                    <div class="stat-label">微调策略</div>
                                </div>
                            </div>
                            <div class="stat-card clickable" @click="openStrategyManage('custom')">
                                <div class="stat-icon"><qc-icon name="rocket" :size="18" /></div>
                                <div class="stat-content">
                                    <div class="stat-value">{{ customs.length }}</div>
                                    <div class="stat-label">自定义策略</div>
                                </div>
                            </div>
                            <div class="stat-card clickable" @click="goShortterm('market-review')">
                                <div class="stat-icon"><qc-icon name="file-text" :size="18" /></div>
                                <div class="stat-content">
                                    <div class="stat-value">{{ marketReviews.length }}</div>
                                    <div class="stat-label">市场复盘</div>
                                </div>
                            </div>
                            <!-- 5.1.0 (T-5.1.4): 研究历史入口 (实验持久化) -->
                            <div class="stat-card clickable" @click="openResearchHistory">
                                <div class="stat-icon"><qc-icon name="folder" :size="18" /></div>
                                <div class="stat-content">
                                    <div class="stat-value">{{ researchHistory.length }}</div>
                                    <div class="stat-label">研究记录</div>
                                </div>
                            </div>
                        </div>
                        <!-- v7.22 (FR-4): 对比块移出 dashboard-grid，独立卡片 + 滚动表格容器 -->
                        <div class="card mt-8">
                            <div class="card-title"><qc-icon name="git-compare" :size="16" /> 跨策略回测对比 <span class="text-sm-tertiary">每策略最近一次回测 · 点击行跳转回测页</span></div>
                            <qc-state-panel v-if="overviewCompareLoading" type="loading"></qc-state-panel>
                            <div v-else-if="!overviewCompareRows.length" class="text-sm-tertiary mt-8">还没有回测实验。到 策略回测 运行一次后，这里会出现跨策略横向对比。</div>
                            <div v-else class="table-container">
                                <table class="qr-compare-table">
                                    <thead>
                                        <tr><th>策略</th><th>年化</th><th>回撤</th><th>夏普</th><th>胜率</th><th>时间</th></tr>
                                    </thead>
                                    <tbody>
                                        <tr v-for="r in overviewCompareRows" :key="'ovc-' + r.sid" class="clickable" @click="goBacktestFor(r.sid)">
                                            <td><strong>{{ LX.sid(r.sid) }}</strong></td>
                                            <td :class="r.annual_return >= 0 ? 'is-rise' : 'is-fall'">{{ fmtPct(r.annual_return) }}</td>
                                            <!-- v7.22: 回撤统一按负向指标展示，避免两条后端路径符号口径相反导致一红一绿 -->
                                            <td class="is-fall">{{ fmtPct(-Math.abs(r.max_drawdown || 0)) }}</td>
                                            <td>{{ fmtNum(r.sharpe_ratio) }}</td>
                                            <!-- v7.22: 胜率无正号；时间单行显示 -->
                                            <td>{{ fmtPct(r.win_rate).replace('+', '') }}</td>
                                            <td class="text-sm-tertiary qr-ts">{{ r.ts ? r.ts.slice(0, 16).replace('T', ' ') : '—' }}</td>
                                        </tr>
                                    </tbody>
                                </table>
                            </div>
                        </div>
                        <!-- 快速入口列表 -->
                        <div class="card-title mt-4"><qc-icon name="link" :size="16" /> 快捷入口</div>
                        <div class="consensus-item clickable" @click="currentSubPage = 'quant-research'">
                            <div class="consensus-badge">1</div>
                            <div class="consensus-info">
                                <div class="consensus-code"><qc-icon name="flask-conical" :size="14" /> 量化研究</div>
                                <div class="consensus-name">策略注册表 · 参数方案 · 因子IC分析 · 参数扫描</div>
                            </div>
                            <span class="market-review-arrow">›</span>
                        </div>
                        <div class="consensus-item clickable" @click="openStrategyManage('template')">
                            <div class="consensus-badge">2</div>
                            <div class="consensus-info">
                                <div class="consensus-code"><qc-icon name="pencil" :size="14" /> 模板编辑</div>
                                <div class="consensus-name">复制母本 → SelectionSpec 微调 → AI 交易码生成</div>
                            </div>
                            <span class="market-review-arrow">›</span>
                        </div>
                        <div class="consensus-item clickable" @click="openStrategyManage('custom')">
                            <div class="consensus-badge">3</div>
                            <div class="consensus-info">
                                <div class="consensus-code"><qc-icon name="rocket" :size="14" /> 全新创建</div>
                                <div class="consensus-name">AI 代写 · 本地回测 · AI 优化</div>
                            </div>
                            <span class="market-review-arrow">›</span>
                        </div>
                        <div class="consensus-item clickable" @click="workbenchTab = 'backtest'; currentSubPage = 'strategy-workbench'">
                            <div class="consensus-badge">4</div>
                            <div class="consensus-info">
                                <div class="consensus-code"><qc-icon name="bar-chart-3" :size="14" /> 回测工作台</div>
                                <div class="consensus-name">单/多策略回测 · 净值曲线 · 年度收益</div>
                            </div>
                            <span class="market-review-arrow">›</span>
                        </div>
                        <div class="consensus-item clickable" @click="goShortterm('market-review')">
                            <div class="consensus-badge">5</div>
                            <div class="consensus-info">
                                <div class="consensus-code"><qc-icon name="file-text" :size="14" /> 市场复盘</div>
                                <div class="consensus-name">AI 每日市场解读 · 三大指数 · 板块资金 · 情绪分析</div>
                            </div>
                            <span class="market-review-arrow">›</span>
                        </div>
                        <!-- 5.1.0 (T-5.1.4): 研究历史入口 (V6.9.1-fix: 异动扫描已删除, 编号 7→6) -->
                        <div class="consensus-item clickable" @click="openResearchHistory">
                            <div class="consensus-badge">6</div>
                            <div class="consensus-info">
                                <div class="consensus-code"><qc-icon name="folder" :size="14" /> 研究记录</div>
                                <div class="consensus-name">因子IC · 分层 · 扫描 · 回测 实验记录 · 对比</div>
                            </div>
                            <span class="market-review-arrow">›</span>
                        </div>
                        </template>
                    </div>
                    <div v-if="currentSubPage === 'quant-research'" class="card">
                        <qc-page-head icon="flask-conical" :title="t('research.quantResearch')"></qc-page-head>
                        <!-- v7.28.2: 页签化 — 策略运行 / 因子研究 / 个股评分 / 参数扫描 (替代页内锚点跳转) -->
                        <div class="flex-wrap-gap-12-mb16-c" role="tablist" aria-label="量化研究工作区">
                            <el-button size="small" :type="qrTab === 'run' ? 'primary' : 'default'" :plain="qrTab !== 'run'" role="tab" :aria-selected="qrTab === 'run'" @click="qrTab = 'run'"><qc-icon name="play" :size="14" /> 策略运行</el-button>
                            <el-button size="small" :type="qrTab === 'factor' ? 'primary' : 'default'" :plain="qrTab !== 'factor'" role="tab" :aria-selected="qrTab === 'factor'" @click="qrTab = 'factor'"><qc-icon name="bar-chart-3" :size="14" /> 因子研究</el-button>
                            <el-button size="small" :type="qrTab === 'score' ? 'primary' : 'default'" :plain="qrTab !== 'score'" role="tab" :aria-selected="qrTab === 'score'" @click="qrTab = 'score'"><qc-icon name="target" :size="14" /> 个股评分</el-button>
                            <el-button size="small" :type="qrTab === 'sweep' ? 'primary' : 'default'" :plain="qrTab !== 'sweep'" role="tab" :aria-selected="qrTab === 'sweep'" @click="qrTab = 'sweep'"><qc-icon name="flask-conical" :size="14" /> 参数扫描</el-button>
                        </div>
                        <!-- v7.28.2: 策略注册表状态只属于「策略运行」页签; 因子/评分/扫描不依赖注册表 -->
                        <template v-if="qrTab === 'run'">
                        <!-- V6.9.4 (F6.2): 持仓数据文件缺失可诊断提示条 (策略定义列表仍可用) -->
                        <div v-if="strategiesWarn" class="text-danger-semibold mt-8" role="alert"><qc-icon name="alert-triangle" :size="14" /> {{ strategiesWarn }}</div>
                        <!-- v3.19 (策略研究 P0): 策略注册表 → schema 表单 → 运行/回测/PTrade 导出 -->
                        <qc-state-panel v-if="strategiesLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="strategiesError" type="error" :title="strategiesErrorText || t('state.strategiesManageError')"
                            :desc="t('state.descService')" @retry="loadStrategies"></qc-state-panel>
                        <qc-state-panel v-else-if="strategies.length === 0" type="empty" icon="flask-conical" :title="t('state.emptyStrategy')" :desc="t('state.descEmptyStrategy')" action-text="去创建策略" action-key="go_strategy"></qc-state-panel>
                        <template v-else>
                            <div id="qr-run" class="flex-wrap mb-4">
                                <div class="stat-card"><div class="stat-icon info"><qc-icon name="flask-conical" :size="18" /></div><div class="stat-label">策略总数</div><div class="stat-value">{{ strategies.length }}</div></div>
                                <div class="stat-card"><div class="stat-icon success"><span class="qc-status-dot is-success"></span></div><div class="stat-label">当前策略</div><div class="stat-value stat-value-lg">{{ activeStrategy ? activeStrategy.name : '—' }}</div></div>
                            </div>
                            <!-- 策略列表: 卡片 + 选择 -->
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-select class="w-select-lg" v-model="activeStrategyId" size="small" placeholder="选择策略" @change="onStrategyChange">
                                    <el-option v-for="s in strategies" :key="s.id" :label="s.name + ' (' + s.id + ')'" :value="s.id" />
                                </el-select>
                                <el-button size="small" type="primary" @click="runActiveStrategy" :loading="strategyRunning"><qc-icon name="play" :size="14" /> 手工运行</el-button>
                                <el-date-picker class="w-150" v-model="runAsOf" type="date" size="small" placeholder="评估日(默认最新)" value-format="YYYY-MM-DD"/>
                                <el-button size="small" @click="exportActivePtradeCode"><qc-icon name="upload" :size="14" /> 导出 PTrade 代码</el-button>
                            </div>
                            <!-- v3.21 (P0-6): 策略纳管卡片 (默认纳管不可删, 可复制调参) -->
                            <div class="strategy-params flex-wrap-gap-12-mb16-c">
                                <div class="strategy-param-row">
                                    <span class="strategy-param-label">纳管</span>
                                    <el-switch v-model="govEnabled" @change="updateGov" />
                                    <span class="strategy-param-label">进日历</span>
                                    <el-switch v-model="govShowCalendar" @change="updateGov" />
                                    <el-select class="w-select-sm" size="small" v-model="govSchedule" @change="updateGov">
                                        <el-option v-for="t in ['20:00','21:00','22:00','08:00']" :key="t" :label="t" :value="t" />
                                    </el-select>
                                    <el-select class="w-select-sm" size="small" v-model="govUniverse" @change="updateGov" :disabled="!govEnabled">
                                        <el-option value="default" label="内置池" />
                                        <el-option value="all" label="全市场" />
                                    </el-select>
                                    <el-button size="small" type="warning" @click="runOnceActive" :loading="govRunning"><qc-icon name="zap" :size="14" /> 立即生成持仓</el-button>
                                    <el-button v-if="lastHoldings" size="small" @click="openLastHoldings"><qc-icon name="file-text" :size="14" /> 查看最近持仓</el-button>
                                    <el-button size="small" @click="cloneStrategy"><qc-icon name="file-text" :size="14" /> 复制为副本调参</el-button>
                                </div>
                            </div>
                            <div v-if="activeStrategy" class="strategy-detail">
                                <div class="text-sm-tertiary-mt8">{{ activeStrategy.description }}</div>
                                <!-- v3.21 (P0-3): 参数方案保存/加载 -->
                                <div class="strategy-params">
                                    <div class="strategy-param-row">
                                        <el-select class="w-select-lg" size="small" v-model="profileSelect" placeholder="加载已存方案" @change="applyProfile">
                                            <el-option v-for="p in profiles" :key="p.id" :label="p.name" :value="p.id" />
                                        </el-select>
                                        <el-input class="w-140" size="small" v-model="profileName" placeholder="方案名" />
                                        <el-button size="small" type="primary" @click="saveProfile" :loading="savingProfile"><qc-icon name="save" :size="14" /> 保存方案</el-button>
                                        <el-button v-if="profileSelect" size="small" type="danger" @click="deleteProfile"><qc-icon name="trash-2" :size="14" /> 删除</el-button>
                                    </div>
                                </div>
                                <!-- schema 驱动参数表单 (v7.14 FR-6: 双列栅格) -->
                                <div class="strategy-params qr-param-grid">
                                    <div v-for="f in activeStrategy.schema" :key="f.key" class="strategy-param-row">
                                        <label class="strategy-param-label">{{ f.label }}</label>
                                        <el-select v-if="f.type === 'enum'" class="w-select-lg" size="small" v-model="paramValues[f.key]" @change="paramValues[f.key] = $event">
                                            <el-option v-for="o in f.options" :key="o" :label="o" :value="o" />
                                        </el-select>
                                        <el-switch v-else-if="f.type === 'bool'" v-model="paramValues[f.key]"></el-switch>
                                        <el-input-number v-else class="w-200" size="small" :min="f.min" :max="f.max" :step="f.step || 1" v-model="paramValues[f.key]"></el-input-number>
                                    </div>
                                </div>
                                <!-- PTrade 代码预览 -->
                                <div v-if="ptradeCode" class="ptrade-code-box">
                                    <div class="strategy-param-label">PTrade 代码预览 ({{ ptradeCode.length }} 字符)</div>
                                    <pre class="ptrade-code-pre">{{ ptradeCode }}</pre>
                                    <el-button size="small" type="primary" @click="copyPtradeCode">复制代码</el-button>
                                </div>
                                <!-- 运行历史 (v7.14 FR-7: 行可展开查看选股明细) -->
                                <div v-if="strategyRuns.length" class="strategy-runs">
                                    <div class="strategy-param-label">最近运行</div>
                                    <div v-for="run in strategyRuns.slice(0, 5)" :key="run.id" class="strategy-run-row">
                                        <span class="strategy-run-status" :class="run.status">{{ run.status_cn || LX.status(run.status) }}</span>
                                        <span class="text-sm">{{ run.mode_cn || LX.mode(run.mode) }} · {{ run.started_at }}</span>
                                        <span v-if="run.summary && run.summary.symbols" class="text-sm">选股 {{ run.summary.symbols.length }} 只</span>
                                        <el-button v-if="run.summary && run.summary.symbols && run.summary.symbols.length" size="small" link type="primary" @click="toggleRunDetail(run.id)">
                                            {{ expandedRunId === run.id ? '收起' : '明细' }}
                                        </el-button>
                                        <div v-if="expandedRunId === run.id && run.summary && run.summary.symbols" class="qr-run-detail mt-8">
                                            <!-- v7.19 (FR-9): 代码 + 中文名同排；后端未命中名称时显式 —，不伪装 -->
                                            <span v-for="sym in run.summary.symbols" :key="sym" class="qc711-badge"
                                                  :title="sym + ' ' + ((run.summary.symbol_names && run.summary.symbol_names[sym]) || '名称缺失')">
                                                {{ sym }} {{ (run.summary.symbol_names && run.summary.symbol_names[sym]) || '—' }}
                                            </span>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </template>
                        </template>

                        <!-- v3.20 (P1-F8): 因子研究 — 单因子IC评价 + 分层回测 -->
                        <template v-if="qrTab === 'factor'">
                        <div id="qr-factor" class="factor-research">
                            <div class="card-title"><qc-icon name="bar-chart-3" :size="16" /> 因子研究 <span class="text-sm-tertiary">窗口默认 = 最近交易日往前 6 个月, 可自定义</span></div>
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-select class="w-select-lg" v-model="factorKey" size="small" placeholder="选择因子">
                                    <el-option-group v-for="g in factorGroupedOptions()" :key="g.category" :label="g.label">
                                        <el-option v-for="f in g.items" :key="f.name" :label="LX.factorWithCategory(f.name, f.category, f.label, f.category_cn)" :value="f.name" />
                                    </el-option-group>
                                </el-select>
                                <!-- v7.14 (FR-2): 研究时间窗口 -->
                                <el-date-picker class="w-260" v-model="factorRange" type="daterange" size="small" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" value-format="YYYY-MM-DD"/>
                                <el-button size="small" type="primary" @click="runFactorIc" :loading="factorIcLoading">IC 分析</el-button>
                                <el-button size="small" @click="runFactorLayer" :loading="factorLayerLoading">分层回测</el-button>
                                <el-button size="small" @click="runFactorDetail" :loading="factorDetailLoading">因子详情</el-button>
                            </div>
                            <!-- v7.14 (FR-3): 数据降级持久警示条 -->
                            <div v-if="factorIcDegraded || factorLayerDegraded || factorDetailDegraded" class="qr-degraded-banner" role="alert">
                                <qc-icon name="alert-triangle" :size="14" /> 数据源不可达，以下结果基于模拟数据，不可作为研究结论
                            </div>
                            <!-- IC 报告 -->
                            <div v-if="factorIcReport" class="factor-ic-report">
                                <div class="grid-auto-fit-140-mb16">
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ fmtNum(factorIcReport.ic_mean) }}</div>
                                        <div class="stat-label">IC 均值</div>
                                    </div>
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ fmtNum(factorIcReport.icir) }}</div>
                                        <div class="stat-label">ICIR</div>
                                    </div>
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ fmtNum(factorIcReport.win_rate) }}</div>
                                        <div class="stat-label">IC>0 胜率</div>
                                    </div>
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ factorIcReport.grade }}</div>
                                        <div class="stat-label">评级</div>
                                    </div>
                                </div>
                                <div class="text-sm-tertiary-mt8">样本 {{ factorIcReport.count }} 日</div>
                                <!-- v7.14 (FR-4): IC 时序曲线 -->
                                <div class="w-100-h240 mt-8" id="factorIcChart"></div>
                            </div>
                            <!-- 分层回测 -->
                            <div v-if="factorLayerResult" class="factor-layer-result">
                                <div class="flex-wrap-gap-12-mb16-c">
                                    <div class="stat-card p-12" v-for="ly in factorLayerResult.layers" :key="ly.layer">
                                        <div class="stat-value text-lg" :class="ly.layer === factorLayerResult.layers.length ? 'up' : (ly.return < 0 ? 'down' : 'flat')">{{ fmtPct(ly.return) }}</div>
                                        <div class="stat-label">层 {{ ly.layer }}</div>
                                    </div>
                                </div>
                                <div class="text-sm-tertiary-mt8" :class="factorLayerResult.monotonic ? 'up' : 'down'">
                                    单调性: {{ factorLayerResult.monotonic ? '单调递增 ✓' : '非单调' }} · 多空价差 {{ fmtPct(factorLayerResult.spread) }}
                                </div>
                                <!-- v7.14 (FR-4): 分层收益柱状图(涨红跌绿) -->
                                <div class="w-100-h240 mt-8" id="factorLayerChart"></div>
                            </div>
                            <!-- T-5.1.16: 因子详情面板 (定义/覆盖度/IC衰减/换手/多重检验/近2年) -->
                            <div v-if="factorDetail" class="factor-detail-panel mt-8">
                                <div class="card-title"><qc-icon name="file-text" :size="16" /> 因子详情 <span class="text-sm-tertiary">{{ factorDetail.meta.name }} · {{ factorDetail.meta.category }}</span></div>
                                <div v-if="factorDetail.meta.description" class="text-sm-tertiary-mt8">{{ factorDetail.meta.description }}</div>
                                <!-- 覆盖度 -->
                                <div class="grid-auto-fit-140-mb16 mt-8">
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ fmtPct(factorDetail.coverage * 100, 0) }}</div>
                                        <div class="stat-label">因子覆盖度</div>
                                    </div>
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ factorDetail.ic_decay.optimal_window || '—' }}</div>
                                        <div class="stat-label">最优持有期</div>
                                    </div>
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ fmtNum(factorDetail.turnover.annual_turnover, 0) }}</div>
                                        <div class="stat-label">年化换手</div>
                                    </div>
                                    <div class="stat-card p-12">
                                        <div class="stat-value text-lg">{{ fmtPct(factorDetail.turnover.cost_drag_pct, 1) }}</div>
                                        <div class="stat-label">年化成本拖累</div>
                                    </div>
                                </div>
                                <!-- IC 衰减 -->
                                <div v-if="factorDetail.ic_decay.windows.length" class="ic-decay-row mt-8">
                                    <span class="text-sm-secondary">IC 衰减:</span>
                                    <span v-for="w in factorDetail.ic_decay.windows" :key="w.window" class="text-sm-primary ic-decay-chip"
                                          :class="{ 'ic-best': w.window === factorDetail.ic_decay.optimal_window }">
                                        {{ w.window }} · IC {{ w.ic_mean != null ? fmtNum(w.ic_mean, 3) : '—' }}
                                    </span>
                                </div>
                                <!-- 多重检验 -->
                                <div class="mt-8" :class="factorDetail.multiple_testing.flagged ? 'text-danger-semibold' : 'text-sm-tertiary'">
                                    {{ factorDetail.multiple_testing.note }}
                                </div>
                                <!-- 近1-2年专测 -->
                                <div v-if="factorDetail.recent && factorDetail.recent.optimal_window" class="text-sm-tertiary-mt8">
                                    近1-2年专测: 最优持有期 {{ factorDetail.recent.optimal_window }}
                                    (衰减比 {{ factorDetail.recent.decay_rate != null ? fmtNum(factorDetail.recent.decay_rate, 2) : '—' }})
                                </div>
                            </div>
                        </div>
                        </template>
                            <!-- v7.12 (FR-7.4-4): 个股评分卡 —— 五维雷达 + 总分 + 否决标记 + 导出 -->
                        <template v-else-if="qrTab === 'score'">
                            <div id="qr-score" class="score-card">
                                <div class="card-title"><qc-icon name="target" :size="16" /> 个股评分卡 <span class="text-sm-tertiary">五维加权(默认 35/35/10/10/10) · 缺维诚实标注 unknown · 支持一票否决</span></div>
                                <div class="flex-wrap-gap-12-mb16-c">
                                    <el-select class="w-select-lg" size="small" v-model="scoreCode" filterable allow-create
                                               default-first-option placeholder="从最近运行结果选择或输入代码">
                                        <el-option v-for="s in lastRunSymbols" :key="'srs-' + s" :label="s" :value="s"></el-option>
                                    </el-select>
                                    <el-tooltip content="基于该股票近一年行情自动预估可算维度(技术面=20日动量自身历史分位); 数据不可得的维度保持 unknown, 绝不编造" placement="top">
                                        <el-button size="small" @click="autoEstimateDims" :loading="scoreAutoLoading" :disabled="!scoreCode"><qc-icon name="zap" :size="14" /> 自动预估维度分</el-button>
                                    </el-tooltip>
                                    <el-button size="small" type="primary" @click="runScore" :loading="scoreLoading"><qc-icon name="play" :size="14" /> 计算评分</el-button>
                                    <el-button size="small" @click="exportScore" :disabled="!scoreResult"><qc-icon name="download" :size="14" /> 导出 CSV</el-button>
                                </div>
                                <div class="grid-auto-fit-140-mb16">
                                    <div class="stat-card p-12" v-for="k in scoreConfigDims" :key="'sd-' + k">
                                        <div class="stat-label">{{ scoreDimLabel(k) }}<span v-if="scoreWeights && scoreWeights[k] != null" class="text-sm-tertiary"> · {{ fmtPct(scoreWeights[k] * 100, 0) }}</span></div>
                                        <el-input size="small" v-model="scoreDims[k]" placeholder="0-100" />
                                    </div>
                                </div>
                                <div class="flex-wrap-gap-12-mb16-c">
                                    <el-checkbox v-model="scoreVeto">一票否决</el-checkbox>
                                    <el-input class="w-260" size="small" v-model="scoreVetoReason" placeholder="否决理由(可选)" :disabled="!scoreVeto" />
                                    <span class="text-sm-tertiary">TopN 建议</span>
                                    <el-input-number class="w-140" size="small" v-model="scoreTopN" :min="1" :max="50" :step="1" controls-position="right" />
                                </div>
                                <!-- 统一四态: 加载 / 错误 / 空 / 结果 -->
                                <qc-state-panel v-if="scoreLoading" type="loading"></qc-state-panel>
                                <qc-state-panel v-else-if="scoreError" type="error" :title="scoreError" desc="请确认已登录且评分服务可用" @retry="runScore"></qc-state-panel>
                                <div v-else-if="!scoreResult" class="text-sm-tertiary-mt8">
                                    填入五维分数后点「计算评分」；任一维度留空会标注 unknown，不会按 0 分计入总分。
                                    <div class="text-sm-tertiary mt-4">提示: 先运行一次策略，即可从上方下拉直接选择本次选股代码并一键预估维度分。</div>
                                    <div v-if="scoreAutoMsg" class="text-sm-tertiary mt-4">{{ scoreAutoMsg }}</div>
                                </div>
                                <template v-else>
                                    <div class="score-radar-row">
                                        <svg viewBox="0 0 120 120" class="score-radar" role="img" aria-label="五维评分雷达图">
                                            <circle cx="60" cy="60" r="44" class="score-radar-grid"></circle>
                                            <circle cx="60" cy="60" r="29.3" class="score-radar-grid"></circle>
                                            <circle cx="60" cy="60" r="14.7" class="score-radar-grid"></circle>
                                            <line v-for="ax in scoreRadarAxes()" :key="'ax-' + ax.key" x1="60" y1="60" :x2="ax.x" :y2="ax.y" class="score-radar-grid"></line>
                                            <polygon :points="scoreRadarPolygon()" class="score-radar-area"></polygon>
                                        </svg>
                                        <div class="score-radar-side">
                                            <div class="stat-card p-12">
                                                <div class="stat-value text-lg" :class="scoreResult.veto_flag ? 'down' : (scoreResult.total_score >= 60 ? 'up' : '')">{{ scoreResult.total_score }}</div>
                                                <div class="stat-label">综合评分 · {{ scoreResult.level }}</div>
                                                <!-- v7.16 FR-8: 缺维度覆盖率标注 -->
                                                <div v-if="scoreResult.coverage_note" class="qc711-note" style="font-size:var(--qc-font-size-xs);color:var(--color-warning)">{{ scoreResult.coverage_note }}</div>
                                                <div class="qc711-note qc-disclaimer" style="font-size:var(--qc-font-size-xs);opacity:.8">{{ t('common.disclaimer') }}</div>
                                            </div>
                                            <div class="flex-wrap-gap-12-mb16-c">
                                                <span class="qc711-badge" :class="scoreResult.veto_flag ? 'qc711-tone-warn' : 'qc711-tone-up'">
                                                    {{ scoreResult.veto_flag ? '一票否决: ' + (scoreResult.veto_reason || '已触发') : '未触发否决' }}
                                                </span>
                                                <span v-if="scoreResult.missing_dimensions && scoreResult.missing_dimensions.length" class="qc711-badge qc711-tone-warn">
                                                    缺维: {{ scoreResult.missing_dimensions.join(' / ') }}
                                                </span>
                                            </div>
                                            <div class="score-dim-list">
                                                <div v-for="row in scoreDimRows()" :key="'row-' + row.key" class="score-dim-row">
                                                    <span class="text-sm-secondary">{{ row.label }}</span>
                                                    <span class="text-sm-primary" :class="{ 'text-sm-tertiary': row.status === 'unknown' }">
                                                        {{ row.status === 'unknown' ? 'unknown' : fmtNum(row.score, 1) }}
                                                    </span>
                                                    <span class="text-sm-tertiary">权重 {{ fmtPct(row.weight * 100, 0) }} · 加权 {{ row.weighted == null ? '—' : fmtNum(row.weighted, 2) }}</span>
                                                </div>
                                            </div>
                                            <div v-if="scoreResult.top_n_suggestion && Object.keys(scoreResult.top_n_suggestion).length" class="text-sm-tertiary-mt8">
                                                TopN 建议: <span v-for="(w, sym) in scoreResult.top_n_suggestion" :key="'tn-' + sym" class="qc711-badge">{{ sym }} {{ fmtPct(w * 100, 0) }}</span>
                                            </div>
                                        </div>
                                    </div>
                                </template>
                            </div>
                        </template>
                            <!-- V4.0 M2-1: 参数网格扫描 (策略实验室) -->
                        <template v-else-if="qrTab === 'sweep'">
                            <div id="qr-sweep" class="sweep-research mt-8">
                                <div class="card-title"><qc-icon name="flask-conical" :size="16" /> 参数扫描 <span class="text-sm-tertiary">网格搜索 → SDK 回测 → 按指标排序</span></div>
                                <div class="flex-wrap-gap-12-mb16-c">
                                    <el-input class="w-260" size="small" v-model="sweepGrid" placeholder='JSON 网格, 如 {"top_n":[10,20,30],"st_filter":[true,false]}' />
                                    <el-button size="small" type="primary" @click="runSweep" :loading="sweepLoading"><qc-icon name="play" :size="14" /> 运行扫描</el-button>
                                    <!-- v7.14 (FR-8): 网格模板一键填充 -->
                                    <el-dropdown trigger="click" @command="applySweepTemplate">
                                        <el-button size="small">网格模板 <qc-icon name="chevron-down" :size="12" /></el-button>
                                        <template #dropdown>
                                            <el-dropdown-menu>
                                                <el-dropdown-item command="topn">选股数梯度</el-dropdown-item>
                                                <el-dropdown-item command="topn_cycle">选股数×调仓周期</el-dropdown-item>
                                                <el-dropdown-item command="topn_st">选股数×剔除ST</el-dropdown-item>
                                            </el-dropdown-menu>
                                        </template>
                                    </el-dropdown>
                                    <span class="text-sm-tertiary">指标: 年化收益(降序)</span>
                                </div>
                                <!-- v7.14 (FR-3): 数据降级持久警示条 -->
                                <div v-if="sweepDegraded" class="qr-degraded-banner mt-8" role="alert">
                                    <qc-icon name="alert-triangle" :size="14" /> 数据源不可达，以下结果基于模拟数据，不可作为研究结论
                                </div>
                                <div v-if="sweepMessage" class="text-sm-tertiary-mt8">{{ sweepMessage }}</div>
                                <!-- V5.0.2 T-5.0.24: 参数稳定性诊断 (高原 + 过拟合判定) -->
                                <div v-if="sweepStability" class="param-stability mt-8" :class="{ 'param-stability-overfit': sweepStability.verdict === 'overfit', 'param-stability-robust': sweepStability.verdict === 'robust' }">
                                    <span class="text-sm-secondary">参数稳定性:</span>
                                    <span v-if="sweepStability.verdict === 'overfit'" class="text-danger-semibold">过拟合风险 (扰动衰减比 {{ fmtNum(sweepStability.spread_ratio) }})</span>
                                    <span v-else-if="sweepStability.verdict === 'robust'" class="text-sm-primary">稳健高原 (衰减比 {{ fmtNum(sweepStability.spread_ratio) }}, 高原覆盖 {{ fmtPct(sweepStability.plateau_ratio * 100, 0) }})</span>
                                    <span v-else class="text-sm-tertiary">{{ sweepStability.note || '稳定性诊断不可用' }}</span>
                                    <span v-if="sweepStability.verdict !== 'unknown'" class="text-sm-tertiary">最优参数 {{ sweepStability.best_param }} · 高原区间 [{{ sweepStability.plateau_min }}, {{ sweepStability.plateau_max }}]</span>
                                </div>
                                <div v-if="sweepResult && sweepResult.length" class="sweep-table mt-8">
                                    <div v-for="(row, i) in sweepResult" :key="i" class="sweep-row flex-wrap-gap-12-mb16-c" :class="{ 'sweep-best': i === 0 }">
                                        <span class="text-sm-secondary w-260">参数: {{ JSON.stringify(row.params) }}</span>
                                        <span class="text-sm-primary">年化 {{ row.annual_return == null ? '—' : (row.annual_return * 100).toFixed(2) + '%' }}</span>
                                        <span class="text-sm-secondary">总收益 {{ row.total_return == null ? '—' : (row.total_return * 100).toFixed(2) + '%' }}</span>
                                        <span class="text-sm-secondary" :class="{ down: row.max_drawdown < -0.2 }">回撤 {{ row.max_drawdown == null ? '—' : (row.max_drawdown * 100).toFixed(2) + '%' }}</span>
                                        <span class="text-sm-secondary">夏普 {{ row.sharpe_ratio == null ? '—' : row.sharpe_ratio.toFixed(2) }}</span>
                                        <span v-if="row.overfit_warning" class="text-sm-tertiary"><qc-icon name="alert-triangle" :size="14" /> 疑似过拟合</span>
                                    </div>
                                </div>
                            </div>
                        </template>
                    </div>
                    <div v-else-if="currentSubPage === 'strategy-workbench' && workbenchTab === 'manage'" class="card">
                        <!-- v7.28.2: 策略工作台 = 策略管理(模板编辑/全新创建) + 策略回测, 页内双页签 -->
                        <qc-page-head icon="layers" title="策略工作台" desc="管理：模板编辑/全新创建 · 回测：选策略跑净值曲线"></qc-page-head>
                        <div class="flex-wrap-gap-12-mb16-c" role="tablist" aria-label="策略工作台视图">
                            <el-button size="small" :type="workbenchTab === 'manage' ? 'primary' : 'default'" :plain="workbenchTab !== 'manage'" role="tab" :aria-selected="workbenchTab === 'manage'" @click="workbenchTab = 'manage'"><qc-icon name="settings" :size="14" /> 策略管理</el-button>
                            <el-button size="small" :type="workbenchTab === 'backtest' ? 'primary' : 'default'" :plain="workbenchTab !== 'backtest'" role="tab" :aria-selected="workbenchTab === 'backtest'" @click="workbenchTab = 'backtest'"><qc-icon name="play" :size="14" /> 策略回测</el-button>
                        </div>
                        <!-- v7.19 (T3.2): 策略工作台 —— 先罗列，再在列表上操作 (PRD 需求 ⑧) -->
                        <qc-strategy-board
                            :rows="strategyCardRows" :loading="strategyOverviewLoading"
                            :error="strategyOverviewError" :degraded="strategyOverviewDegraded"
                            :keyword="overviewKeyword" :sort-key="overviewSortKey" :only-enabled="overviewOnlyEnabled"
                            @update:keyword="overviewKeyword = $event"
                            @update:sortKey="overviewSortKey = $event"
                            @update:onlyEnabled="overviewOnlyEnabled = $event"
                            @backtest="goBacktestFor" @detail="openStrategyManageFor"
                            @retry="loadStrategyOverview(true)"></qc-strategy-board>

                        <!-- v7.28.2: 模式切换上移到列表之后，先选「模板编辑/全新创建」再看对应配置 -->
                        <div class="flex-gap-8-mb16">
                            <el-button :type="strategyManageMode === 'template' ? 'primary' : ''" size="small" @click="strategyManageMode = 'template'"><qc-icon name="settings" :size="14" /> 模板编辑</el-button>
                            <el-button :type="strategyManageMode === 'custom' ? 'primary' : ''" size="small" @click="strategyManageMode = 'custom'"><qc-icon name="rocket" :size="14" /> 全新创建</el-button>
                        </div>

                        <!-- v7.11 (FR-7.11-4): 参数锁定与追踪 — 消费 /api/strategies/{sid}/lock* (v7.14: 默认折叠, 未使用者不占首屏) -->
                        <div v-if="activeStrategyId && strategyManageMode === 'template'" class="qc711-mt12">
                            <el-collapse class="qr-lock-collapse">
                                <el-collapse-item name="lock" title="参数锁定与追踪 (审计/校验一致)">
                                    <qc-param-lock :sid="activeStrategyId || ''" :params="paramValues"></qc-param-lock>
                                </el-collapse-item>
                            </el-collapse>
                        </div>
                        <div class="flex-gap-8-mb16">
                            <el-button :type="strategyManageMode === 'template' ? 'primary' : ''" size="small" @click="strategyManageMode = 'template'"><qc-icon name="settings" :size="14" /> 模板编辑</el-button>
                            <el-button :type="strategyManageMode === 'custom' ? 'primary' : ''" size="small" @click="strategyManageMode = 'custom'"><qc-icon name="rocket" :size="14" /> 全新创建</el-button>
                        </div>
                        <!-- 6.3.1 (T-6.3.1.3): 四态统一 — 策略管理加载/错误/空态 -->
                        <qc-state-panel v-if="strategiesLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="strategiesError" type="error" :title="strategiesErrorText || t('state.strategiesManageError')" :desc="t('state.descService')" @retry="loadStrategies"></qc-state-panel>
                        <qc-state-panel v-else-if="strategies.length === 0 && variants.length === 0 && customs.length === 0" type="empty" icon="layers" :title="t('state.emptyStrategyManage')" :desc="t('state.descEmptyStrategyManage')" action-text="去创建策略" action-key="go_strategy"></qc-state-panel>
                        <template v-if="strategyManageMode === 'template'">
                        <!-- v3.22 (I3A): 第1步 选择母本 + 复制 -->
                        <div class="strategy-params flex-wrap-gap-12-mb16-c">
                            <span class="strategy-param-label">母本策略</span>
                            <el-select class="w-select-lg" size="small" v-model="activeStrategyId" placeholder="选择母本" @change="onStrategyChange">
                                <el-option v-for="s in strategies" :key="s.id" :label="s.name + ' (' + s.id + ')'" :value="s.id" />
                            </el-select>
                            <el-input class="w-160" size="small" v-model="profileName" placeholder="新策略名(可选)" />
                            <el-button size="small" type="primary" @click="cloneNewStrategy" :loading="variantBusy"><qc-icon name="file-text" :size="14" /> 复制为微调策略</el-button>
                            <el-button size="small" @click="loadVariants"><qc-icon name="refresh" :size="14" /> 刷新列表</el-button>
                        </div>
                        <!-- variant 列表 -->
                        <div v-if="variants.length" class="strategy-params flex-wrap-gap-12-mb16-c">
                            <span class="strategy-param-label">微调策略</span>
                            <el-select class="w-select-lg" size="small" v-model="variantSelected" placeholder="选择微调策略" @change="selectVariant(variantSelected)">
                                <el-option v-for="v in variants" :key="v.id" :label="(v.name || v.id) + ' (' + v.id + ')'" :value="v.id" />
                            </el-select>
                            <el-button size="small" type="warning" @click="runVariantOnce" :loading="variantBusy"><qc-icon name="zap" :size="14" /> 生成持仓矩阵</el-button>
                        </div>
                        <div v-if="variantMsg" class="text-sm-primary mt-8">{{ variantMsg }}</div>
                        <!-- v3.22 (I3A): 第2步 SelectionSpec 微调协议 -->
                        <div v-if="variantSelected && variantSpec" class="strategy-params">
                            <div class="section-title-base mt-8"><qc-icon name="target" :size="16" /> SelectionSpec 微调选股协议 <span class="text-sm-tertiary">纯收紧约束: 仅在持仓矩阵内二次筛选</span></div>
                            <div class="flex-wrap-gap-12-mb16-c">
                                <div class="strategy-param-row">
                                    <label class="strategy-param-label">持仓数量</label>
                                    <el-input-number class="w-140" size="small" :min="1" :max="50" v-model="variantSpec.stock_count" />
                                </div>
                                <div class="strategy-param-row">
                                    <label class="strategy-param-label">调仓周期</label>
                                    <el-input-number class="w-140" size="small" :min="1" :max="60" v-model="variantSpec.rebalance_cycle" />
                                </div>
                                <div class="strategy-param-row">
                                    <label class="strategy-param-label">剔除 ST</label>
                                    <el-switch v-model="variantSpec.exclude_st" />
                                </div>
                                <div class="strategy-param-row">
                                    <label class="strategy-param-label">指数成分</label>
                                    <el-select class="w-select-md" size="small" v-model="variantSpec.index_membership" clearable>
                                        <el-option value="hs300" label="沪深300" />
                                        <el-option value="zz500" label="中证500" />
                                        <el-option value="zz1000" label="中证1000" />
                                    </el-select>
                                </div>
                                <div class="strategy-param-row">
                                    <label class="strategy-param-label">行业偏好</label>
                                    <el-input class="w-200" size="small" v-model="specIndustryText" placeholder="逗号分隔, 如 电子,医药" />
                                </div>
                                <div class="strategy-param-row">
                                    <label class="strategy-param-label">市值范围(亿)</label>
                                    <el-input class="w-200" size="small" v-model="specCapText" placeholder="如 50,2000 (留空不限)" />
                                </div>
                            </div>
                            <el-button size="small" type="primary" @click="saveVariantSpec" :loading="variantSaving"><qc-icon name="save" :size="14" /> 保存 SelectionSpec</el-button>
                        </div>
                        <!-- v3.22 (I3A): 第3步 AI 交易码 -->
                        <div v-if="variantSelected" class="strategy-params">
                            <div class="section-title-base mt-8"><qc-icon name="bot" :size="16" /> AI 交易码 <span class="text-sm-tertiary">读取持仓矩阵 + SelectionSpec → PTrade 兼容代码(含风控)</span></div>
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-button size="small" type="primary" @click="genVariantAiCode" :loading="aiCodeLoading"><qc-icon name="zap" :size="14" /> 生成 AI 交易码</el-button>
                                <el-button size="small" @click="copyVariantCode" :disabled="!aiCode"><qc-icon name="file-text" :size="14" /> 复制代码</el-button>
`;window.__quantModules=window.__quantModules||{};window.__quantModules.researchPage=window.__quantModules.researchPage||{};window.__quantModules.researchPage.part2=`                            </div>
                            <div v-if="aiCode" class="ptrade-code-pre">{{ aiCode }}</div>
                        </div>
                        </template>
                        <template v-else>
                        <!-- v3.22 (I3B): 第1步 AI 代写 -->
                        <div class="strategy-params">
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-input class="w-180" size="small" v-model="customName" placeholder="策略名(如 均线突破)" />
                                <el-button size="small" type="primary" @click="genCustomCode" :loading="customGenLoading"><qc-icon name="bot" :size="14" /> AI 代写</el-button>
                                <el-button size="small" @click="loadCustoms"><qc-icon name="refresh" :size="14" /> 刷新列表</el-button>
                            </div>
                            <el-input type="textarea" :rows="3" size="small" v-model="customPrompt"
                                placeholder="描述策略思路, 如: 双均线金叉买入, 死叉卖出, 单只仓位20%, 止损8%" class="w-full" />
                        </div>
                        <!-- 自定义策略列表 -->
                        <div v-if="customs.length" class="strategy-params flex-wrap-gap-12-mb16-c">
                            <span class="strategy-param-label">自定义策略</span>
                            <el-select class="w-select-lg" size="small" v-model="customSelected" placeholder="选择策略">
                                <el-option v-for="c in customs" :key="c.id" :label="(c.name || c.id) + ' (' + c.id + ')'" :value="c.id" />
                            </el-select>
                            <el-button size="small" @click="loadCustomCode" :disabled="!customSelected"><qc-icon name="file-text" :size="14" /> 读取代码</el-button>
                            <el-button size="small" type="warning" @click="runCustomBacktest" :loading="customBtLoading"><qc-icon name="zap" :size="14" /> 本地回测</el-button>
                            <el-button size="small" type="primary" @click="runCustomOptimize" :loading="customOptLoading"><qc-icon name="brain" :size="14" /> AI 优化</el-button>
                        </div>
                        <div v-if="customMsg" class="text-sm-primary mt-8">{{ customMsg }}</div>
                        <!-- 代码区 -->
                        <div v-if="customCode" class="strategy-params">
                            <div class="section-title-base mt-8"><qc-icon name="code" :size="16" /> 策略代码 <span class="text-sm-tertiary">PTrade 兼容</span></div>
                            <pre class="ptrade-code-pre">{{ customCode }}</pre>
                            <div class="flex-wrap-gap-12-mb16-c">
                                <el-button size="small" @click="copyCustomCode"><qc-icon name="file-text" :size="14" /> 复制代码</el-button>
                            </div>
                        </div>
                        <!-- 回测结果 -->
                        <div v-if="customBtResult" class="strategy-params">
                            <div class="section-title-base mt-8"><qc-icon name="bar-chart-3" :size="16" /> 回测结果</div>
                            <!-- v7.14 (FR-9): 静态持仓近似回测警示 -->
                            <div class="qr-degraded-banner" role="note">
                                <qc-icon name="alert-triangle" :size="14" /> 静态持仓近似回测（未逐日执行策略逻辑），仅供方向性参考
                            </div>
                            <div class="custom-bt-grid">
                                <div class="custom-bt-item"><span class="text-sm-tertiary">标的</span><b>{{ customBtResult.symbols.length }}</b></div>
                                <div class="custom-bt-item"><span class="text-sm-tertiary">区间</span><b>{{ customBtResult.dates[0] }} → {{ customBtResult.dates[1] }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">年化</span><b>{{ fmtPct(customBtResult.metrics.annual_return_pct) }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">最大回撤</span><b>{{ fmtPct(customBtResult.metrics.max_drawdown_pct) }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">夏普</span><b>{{ fmtNum(customBtResult.metrics.sharpe) }}</b></div>
                                <div v-if="customBtResult.metrics" class="custom-bt-item"><span class="text-sm-tertiary">胜率</span><b>{{ fmtPct(customBtResult.metrics.win_rate_pct) }}</b></div>
                            </div>
                        </div>
                        </template>
                    </div>
                    <div v-else-if="currentSubPage === 'strategy-workbench' && workbenchTab === 'backtest'" class="card">
                        <qc-page-head icon="layers" title="策略工作台" desc="管理：模板编辑/全新创建 · 回测：选策略跑净值曲线"></qc-page-head>
                        <div class="flex-wrap-gap-12-mb16-c" role="tablist" aria-label="策略工作台视图">
                            <el-button size="small" :type="workbenchTab === 'manage' ? 'primary' : 'default'" :plain="workbenchTab !== 'manage'" role="tab" :aria-selected="workbenchTab === 'manage'" @click="workbenchTab = 'manage'"><qc-icon name="settings" :size="14" /> 策略管理</el-button>
                            <el-button size="small" :type="workbenchTab === 'backtest' ? 'primary' : 'default'" :plain="workbenchTab !== 'backtest'" role="tab" :aria-selected="workbenchTab === 'backtest'" @click="workbenchTab = 'backtest'"><qc-icon name="play" :size="14" /> 策略回测</el-button>
                        </div>
                        <!-- v7.19 (T3.2): 策略工作台 —— 先罗列，再在列表上操作 (PRD 需求 ⑧) -->
                        <!-- v7.29: 回测页签开启多选 —— 勾选/全选后一键批量回测 -->
                        <qc-strategy-board
                            :rows="strategyCardRows" :loading="strategyOverviewLoading"
                            :error="strategyOverviewError" :degraded="strategyOverviewDegraded"
                            :keyword="overviewKeyword" :sort-key="overviewSortKey" :only-enabled="overviewOnlyEnabled"
                            :selectable="true" :selected="backtestSelected"
                            @update:keyword="overviewKeyword = $event"
                            @update:sortKey="overviewSortKey = $event"
                            @update:onlyEnabled="overviewOnlyEnabled = $event"
                            @update:selected="backtestSelected = $event"
                            @backtest="goBacktestFor" @detail="openStrategyManageFor"
                            @retry="loadStrategyOverview(true)"></qc-strategy-board>

                        <!-- v3.2.0-T21: 回测参数 (v7.14 FR-1: 下拉动态拉取注册表) -->
                        <div class="card-title"><qc-icon name="sliders-horizontal" :size="14" /> 回测设置</div>
                        <div class="flex-wrap-gap-12-mb16-c">
                            <el-select class="w-select-md" v-model="backtestStrategy" size="small" placeholder="单选策略" :loading="!backtestStrategies.length" @change="pickBacktestStrategy">
                                <el-option v-for="s in backtestStrategies" :key="s.id" :label="s.name + ' (' + s.id + ')'" :value="s.id" />
                            </el-select>
                            <el-date-picker class="w-260" v-model="backtestRange" type="daterange" size="small" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" value-format="YYYY-MM-DD"/>
                            <!-- v7.19 (T3.1): 快捷档 — 默认 18 个月，一键切换常用窗口，避免每次手点日历 -->
                            <div class="qc-bt-quick" role="group" aria-label="回测区间快捷档">
                                <el-button v-for="m in [6, 12, 18, 36]" :key="m" size="small"
                                           :type="backtestMonths === m ? 'primary' : 'default'"
                                           :plain="backtestMonths !== m" @click="setBacktestMonths(m)">{{ m }}个月</el-button>
                            </div>
                            <el-input-number class="w-140" v-model="backtestCapital" size="small" :min="10000" :step="100000"/>
                            <span class="text-sm-tertiary">初始资金（元）</span>
                            <el-button type="primary" size="small" @click="runBacktest" :loading="backtestRunning" :disabled="backtestRunning || (!backtestSelected.length && !backtestStrategy)">
                                <qc-icon name="play" :size="14" /> {{ backtestSelected.length > 1 ? ('批量回测 (' + backtestSelected.length + ')') : '运行回测' }}
                            </el-button>
                            <el-button v-if="backtestRunning" size="small" @click="cancelBacktest">取消</el-button>
                        </div>
                        <!-- v7.29: 任务进度 —— 重计算在独立子进程运行, 页面可继续操作 -->
                        <div v-if="backtestRunning" class="mb-12">
                            <el-progress :percentage="backtestProgress" :stroke-width="10" :text-inside="true"></el-progress>
                            <div class="text-sm-tertiary mt-4">{{ backtestMessage || '计算中…' }}</div>
                        </div>
                        <!-- v7.19 (T3.1): 参数回显 — 让用户核对「我选的区间/资金」是否真被采用 -->
                        <div class="text-sm-tertiary-mt8" v-if="backtestResult && backtestResult.used_range">
                            本次回测口径：区间 {{ backtestResult.used_range }} · 初始资金
                            {{ backtestResult.initial_capital != null ? fmtNum(backtestResult.initial_capital) : '—' }} 元
                            · 费率 0.03% · 滑点 0.1%
                        </div>
                        <!-- v7.14 (FR-3): 数据降级持久警示条 (不可作为研究结论) -->
                        <div v-if="backtestDegraded" class="qr-degraded-banner" role="alert">
                            <qc-icon name="alert-triangle" :size="14" /> 数据源不可达，以下结果基于模拟数据，不可作为研究结论
                        </div>
                        <!-- v7.24 FR-3: 可信度门禁未通过（未来函数/样本/口径）→ 阻断正常展示 -->
                        <div v-if="backtestResult && backtestResult.credible === false" class="qr-degraded-banner" role="alert">
                            <qc-icon name="alert-triangle" :size="14" /> 结论不可信：{{ (backtestResult.credibility_reasons || []).join('；') }}
                        </div>
                        <!-- 回测结果 -->
                        <!-- v7.29: 批量回测时指标卡只代表首个成功策略, 明确提示去看对比表 -->
                        <div v-if="backtestResult && backtestBatchRows.length > 1" class="text-sm-tertiary-mt8">
                            指标卡为首个成功策略（共 {{ backtestBatchRows.length }} 个），分策略对比与等权组合见下方
                        </div>
                        <template v-if="backtestResult">
                            <div class="grid-auto-fit-140-mb16">
                                <div class="stat-card p-12">
                                    <div class="stat-value text-lg">{{ fmtPct(backtestResult.total_return_pct) }}</div>
                                    <el-tooltip content="区间累计收益率 = (期末净值 / 期初净值 - 1) × 100%" placement="top"><div class="stat-label">总收益率 ⓘ</div></el-tooltip>
                                </div>
                                <div class="stat-card p-12">
                                    <div class="stat-value text-lg" :title="backtestResult.annual_return_reason || ''">{{ backtestResult.sample_insufficient ? '样本不足（<18个月）' : fmtPct(backtestResult.annual_return_pct) }}</div>
                                    <el-tooltip content="年化收益 = 区间收益折算为 1 年期复利收益; 样本不足 18 个月时不输出年化" placement="top"><div class="stat-label">年化收益 ⓘ</div></el-tooltip>
                                </div>
                                <div class="stat-card p-12">
                                    <div class="stat-value text-lg">{{ fmtPct(backtestResult.max_drawdown_pct) }}</div>
                                    <el-tooltip content="最大回撤 = 净值从峰值到谷底的最大跌幅, 负值表示亏损幅度" placement="top"><div class="stat-label">最大回撤 ⓘ</div></el-tooltip>
                                </div>
                                <div class="stat-card p-12">
                                    <div class="stat-value text-lg">{{ fmtNum(backtestResult.sharpe_ratio) }}</div>
                                    <el-tooltip content="夏普比率 = 年化超额收益 / 年化波动率; >1 较好, >2 优秀; 样本内交易数不足时 profit_factor 与 Kelly 仓位建议会显示 0.0(非异常)" placement="top"><div class="stat-label">夏普比率 ⓘ</div></el-tooltip>
                                </div>
                            </div>
                            <!-- v7.19 (T3.1): 金额口径的两张卡 — 「赚了多少钱」比百分比更直观 -->
                            <div class="grid-auto-fit-140-mb16" v-if="backtestResult.final_equity !== ''">
                                <div class="stat-card p-12">
                                    <div class="stat-value text-lg">{{ fmtNum(backtestResult.final_equity) }}</div>
                                    <div class="stat-label">期末权益（元）</div>
                                </div>
                                <div class="stat-card p-12">
                                    <div class="stat-value text-lg" :class="Number(backtestResult.total_pnl) >= 0 ? 'qc-pnl-up' : 'qc-pnl-down'">{{ Number(backtestResult.total_pnl) >= 0 ? '+' : '' }}{{ fmtNum(backtestResult.total_pnl) }}</div>
                                    <div class="stat-label">总盈亏（元）</div>
                                </div>
                            </div>
                            <!-- v7.29: 多策略分策略对比 + 等权组合汇总 -->
                            <el-table v-if="backtestBatchRows.length > 1" :data="backtestBatchRows" size="small" class="mb-12" max-height="260">
                                <el-table-column prop="name" label="策略" min-width="160" show-overflow-tooltip></el-table-column>
                                <el-table-column label="状态" width="80">
                                    <template #default="p">
                                        <span v-if="p.row.ok" class="qc-pnl-up">成功</span>
                                        <span v-else class="qc-pnl-down" :title="p.row.error">失败</span>
                                    </template>
                                </el-table-column>
                                <el-table-column label="总收益" width="100">
                                    <template #default="p">{{ p.row.total_return_pct === '' ? '—' : fmtPct(p.row.total_return_pct) }}</template>
                                </el-table-column>
                                <el-table-column label="年化" width="100">
                                    <template #default="p">{{ p.row.annual_return_pct === '' ? '样本不足' : fmtPct(p.row.annual_return_pct) }}</template>
                                </el-table-column>
                                <el-table-column label="最大回撤" width="100">
                                    <template #default="p">{{ p.row.max_drawdown_pct === '' ? '—' : fmtPct(p.row.max_drawdown_pct) }}</template>
                                </el-table-column>
                                <el-table-column label="夏普" width="90">
                                    <template #default="p">{{ fmtNum(p.row.sharpe_ratio) }}</template>
                                </el-table-column>
                                <el-table-column label="期末权益" width="130">
                                    <template #default="p">{{ fmtNum(p.row.final_equity) }}</template>
                                </el-table-column>
                                <el-table-column label="总盈亏" width="130">
                                    <template #default="p">{{ fmtNum(p.row.total_pnl) }}</template>
                                </el-table-column>
                            </el-table>
                            <div v-if="backtestBatchRows.length > 1 && backtestPortfolio && backtestPortfolio.ok" class="grid-auto-fit-140-mb16">
                                <div class="stat-card p-12"><div class="stat-value text-lg">{{ fmtPct(backtestPortfolio.metrics.total_return) }}</div><div class="stat-label">等权组合总收益</div></div>
                                <div class="stat-card p-12"><div class="stat-value text-lg">{{ backtestPortfolio.metrics.annual_return == null ? '样本不足' : fmtPct(backtestPortfolio.metrics.annual_return) }}</div><div class="stat-label">等权组合年化</div></div>
                                <div class="stat-card p-12"><div class="stat-value text-lg">{{ fmtPct(backtestPortfolio.metrics.max_drawdown) }}</div><div class="stat-label">等权组合最大回撤</div></div>
                                <div class="stat-card p-12"><div class="stat-value text-lg">{{ fmtNum(backtestPortfolio.metrics.sharpe_ratio) }}</div><div class="stat-label">等权组合夏普</div></div>
                            </div>
                            <div class="w-100-h320" id="backtestEquityChart"></div>
                            <div class="text-sm-tertiary-mt8">
                                {{ backtestResult.message || '' }}
                            </div>
                        </template>
                        <qc-state-panel v-else-if="backtestError" type="error" :title="t('state.backtestError')" :desc="t('state.descBacktest')" @retry="runBacktest"></qc-state-panel>
                        <qc-state-panel v-else type="empty" icon="bar-chart-3" title="准备开始回测" desc="选择策略和日期范围后点击「运行回测」" action-text="去选择策略" action-key="go_strategy"></qc-state-panel>
                    </div>
                    <!-- 5.1.0 (T-5.1.4): 研究历史子页 (实验持久化列表/对比) -->
                    <div v-else-if="currentSubPage === 'research-history'" class="card">
                        <qc-page-head icon="folder" title="研究记录" desc="因子IC / 分层 / 扫描 / 回测 的统一实验入口"></qc-page-head>
                        <!-- 类型过滤 -->
                        <div class="flex-wrap-gap-12-mb16-c">
                            <el-radio-group v-model="researchHistoryType" size="small" @change="loadResearchHistory">
                                <el-radio-button value="">全部</el-radio-button>
                                <el-radio-button value="factor_ic">因子IC</el-radio-button>
                                <el-radio-button value="layer">分层</el-radio-button>
                                <el-radio-button value="sweep">扫描</el-radio-button>
                                <el-radio-button value="backtest">回测</el-radio-button>
                                <el-radio-button value="timing_matrix">择时矩阵</el-radio-button>
                                <el-radio-button value="timing">择时</el-radio-button>
                                <el-radio-button value="market_state">市场状态</el-radio-button>
                            </el-radio-group>
                            <span class="text-sm-tertiary">勾选 ≤10 条可对比</span>
                            <el-button size="small" :loading="researchExportLoading" @click="exportResearchHistory"><qc-icon name="download" :size="14" /> 导出 CSV</el-button>
                        </div>
                        <qc-state-panel v-if="researchHistoryLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="researchHistoryError" type="error" title="研究记录加载失败" :desc="t('state.descNetwork')" @retry="loadResearchHistory"></qc-state-panel>
                        <qc-state-panel v-else-if="!researchHistory.length" type="empty" icon="flask-conical" title="暂无研究实验" desc="运行因子IC / 分层 / 参数扫描 / 回测后，结果将自动记录在此" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                        <template v-else>
                            <!-- 对比按钮 -->
                            <div v-if="researchHistorySelected.length >= 2" class="flex-c-gap-8 mb-12">
                                <el-button size="small" type="primary" :loading="researchCompareLoading" @click="runResearchCompare"><qc-icon name="bar-chart-3" :size="14" /> 对比所选 ({{ researchHistorySelected.length }})</el-button>
                                <el-button size="small" @click="researchHistorySelected = []">清空选择</el-button>
                            </div>
                            <!-- 对比结果 -->
                            <div v-if="researchCompareRows.length" class="card mb-12">
                                <div class="card-title"><qc-icon name="trending-up" :size="16" /> 实验对比</div>
                                <div class="table-container">
                                    <table class="bt-compare-table">
                                        <thead>
                                            <tr>
                                                <th>实验</th>
                                                <th>类型</th>
                                                <th>IC均值</th>
                                                <th>ICIR</th>
                                                <th>胜率</th>
                                                <th>年化</th>
                                                <th>回撤</th>
                                                <th>夏普</th>
                                            </tr>
                                        </thead>
                                        <tbody>
                                            <tr v-for="row in researchCompareRows" :key="row.id">
                                                <td>{{ researchSubjectLabel(row) }}</td>
                                                <td>{{ researchTypeLabel(row.type) }}</td>
                                                <td>{{ row.summary.ic_mean != null ? fmtNum(row.summary.ic_mean) : '—' }}</td>
                                                <td>{{ row.summary.icir != null ? fmtNum(row.summary.icir) : '—' }}</td>
                                                <td>{{ row.summary.win_rate != null ? fmtNum(row.summary.win_rate) + '%' : '—' }}</td>
                                                <td>{{ row.summary.annual_return != null ? fmtNum(row.summary.annual_return) + '%' : '—' }}</td>
                                                <td>{{ row.summary.max_drawdown != null ? fmtNum(row.summary.max_drawdown) + '%' : '—' }}</td>
                                                <td>{{ row.summary.sharpe_ratio != null ? fmtNum(row.summary.sharpe_ratio) : '—' }}</td>
                                            </tr>
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                            <!-- 实验列表 -->
                            <div v-for="exp in researchHistory" :key="exp.id" class="card mb-12">
                                <div class="flex-between-start-wrap">
                                    <div class="flex-c-gap-8">
                                        <el-checkbox :model-value="researchHistorySelected.includes(exp.id)"
                                            @change="toggleResearchSelect(exp.id)"></el-checkbox>
                                        <span class="strategy-name">{{ researchSubjectLabel(exp) }}</span>
                                        <span class="strategy-tag">{{ researchTypeLabel(exp.type) }}</span>
                                        <span class="text-xs-tertiary ml-8">{{ exp.created_at }}</span>
                                    </div>
                                    <div class="flex-c-gap-8">
                                        <el-button size="small" link type="primary" @click="toggleResearchDetail(exp.id)">详情</el-button>
                                        <el-button size="small" link type="danger" @click="deleteResearchHistory(exp.id)">删除</el-button>
                                    </div>
                                </div>
                                <div class="flex-wrap-gap-12-mb16-c mt-8">
                                    <span v-if="exp.summary.ic_mean != null" class="text-sm-secondary">IC均值 <strong>{{ fmtNum(exp.summary.ic_mean) }}</strong></span>
                                    <span v-if="exp.summary.icir != null" class="text-sm-secondary">ICIR <strong>{{ fmtNum(exp.summary.icir) }}</strong></span>
                                    <span v-if="exp.summary.win_rate != null" class="text-sm-secondary">胜率 <strong>{{ fmtPct(exp.summary.win_rate) }}</strong></span>
                                    <span v-if="exp.summary.annual_return != null" class="text-sm-secondary">年化 <strong>{{ fmtPct(exp.summary.annual_return) }}</strong></span>
                                    <span v-if="exp.summary.max_drawdown != null" class="text-sm-secondary">回撤 <strong>{{ fmtPct(exp.summary.max_drawdown) }}</strong></span>
                                    <span v-if="exp.summary.sharpe_ratio != null" class="text-sm-secondary">夏普 <strong>{{ fmtNum(exp.summary.sharpe_ratio) }}</strong></span>
                                    <span v-if="exp.summary.monotonic != null" class="text-sm-secondary">单调 <strong>{{ exp.summary.monotonic ? '✓' : '✗' }}</strong></span>
                                    <span v-if="exp.summary.spread != null" class="text-sm-secondary">多空价差 <strong>{{ fmtPct(exp.summary.spread) }}</strong></span>
                                    <span v-if="exp.summary.best_param" class="text-sm-secondary">最优参数 <strong>{{ JSON.stringify(exp.summary.best_param) }}</strong></span>
                                </div>
                                <div v-if="exp.date_range && exp.date_range.length" class="text-xs-tertiary">区间 {{ exp.date_range.join(' → ') }} · v{{ exp.app_version }}</div>
                                <template v-if="researchDetailId === exp.id">
                                    <div class="card mt-8">
                                        <div class="card-title">实验详情 <span class="text-sm-tertiary">{{ researchTypeLabel(exp.type) }} · {{ exp.id }}</span></div>
                                        <div class="grid-auto-fit-140-mb16 mt-8">
                                            <div class="stat-card p-12" v-if="exp.summary && exp.summary.ic_mean != null"><div class="stat-value text-lg">{{ fmtNum(exp.summary.ic_mean) }}</div><div class="stat-label">IC 均值</div></div>
                                            <div class="stat-card p-12" v-if="exp.summary && exp.summary.icir != null"><div class="stat-value text-lg">{{ fmtNum(exp.summary.icir) }}</div><div class="stat-label">ICIR</div></div>
                                            <div class="stat-card p-12" v-if="exp.summary && exp.summary.annual_return != null"><div class="stat-value text-lg">{{ fmtPct(exp.summary.annual_return) }}</div><div class="stat-label">年化</div></div>
                                            <div class="stat-card p-12" v-if="exp.summary && exp.summary.max_drawdown != null"><div class="stat-value text-lg">{{ fmtPct(exp.summary.max_drawdown) }}</div><div class="stat-label">最大回撤</div></div>
                                            <div class="stat-card p-12" v-if="exp.summary && exp.summary.sharpe_ratio != null"><div class="stat-value text-lg">{{ fmtNum(exp.summary.sharpe_ratio) }}</div><div class="stat-label">夏普</div></div>
                                            <div class="stat-card p-12" v-if="exp.summary && exp.summary.win_rate != null"><div class="stat-value text-lg">{{ fmtPct(exp.summary.win_rate) }}</div><div class="stat-label">胜率</div></div>
                                        </div>
                                        <div class="text-sm-tertiary-mt8">实验 ID {{ exp.id }} · 版本 v{{ exp.app_version || '—' }}<span v-if="exp.created_at"> · 生成于 {{ exp.created_at }}</span></div>
                                        <div v-if="exp.date_range && exp.date_range.length" class="text-sm-tertiary mt-4">区间 {{ exp.date_range.join(' → ') }}</div>
                                        <div v-if="exp.params && Object.keys(exp.params).length" class="text-sm-tertiary mt-4">参数 {{ JSON.stringify(exp.params) }}</div>
                                        <el-collapse class="mt-8">
                                            <el-collapse-item name="raw" title="完整原始记录 (JSON)">
                                                <pre class="research-detail-pre">{{ JSON.stringify(exp, null, 2) }}</pre>
                                            </el-collapse-item>
                                        </el-collapse>
                                    </div>
                                </template>
                            </div>
                        </template>
                    </div>
                    <!-- v3.17.2 FR-3.17.2 市场复盘代码起点 -->
                    <div v-else-if="currentSubPage === 'market-review'" class="card market-review-card">
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作 (返回/刷新) -->
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <el-button v-if="selectedReviewDate" size="small" @click="selectedReviewDate = ''">← 返回列表</el-button>
                                <el-button size="small" @click="loadMarketReviews" aria-label="刷新市场复盘"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>

                        <!-- V5.15 (F8.2): 双栏 — 左日期中栏 (指标摘要) + 右内容 (列表/详情) -->
                        <div class="market-review-split" data-split-root>
                            <!-- 左: 日期中栏 (类似复盘日历) -->
                            <div class="market-review-date-list">
                                <div class="market-review-date-list-head">
                                    <span>复盘日期</span>
                                    <el-button size="small" text @click="loadMarketReviews" aria-label="刷新复盘日期"><qc-icon name="refresh" :size="14" /></el-button>
                                </div>
                                <div v-if="marketReviewLoading" class="color-secondary market-review-date-empty">加载中…</div>
                                <div v-else-if="!marketReviews.length" class="color-secondary market-review-date-empty">暂无复盘日期</div>
                                <!-- 6.3.1 (T-6.3.1.2): 复盘日期逐交易日累积可超 200 行 → 虚拟滚动 (行高常量 66px, 见 layout.css) -->
                                <qc-virtual-list v-else class="market-review-date-items" :items="marketReviews" :row-height="66" :aria-label="t('a11y.reviewDateList')">
                                    <template #default="{ item }">
                                    <div class="market-review-date-item"
                                         :class="{ 'is-active': item.date === selectedReviewDate }" role="button" tabindex="0"
                                         :aria-current="item.date === selectedReviewDate ? 'true' : null"
                                         @click="toggleMarketReviewDate(item.date)"
                                         @keydown.enter.prevent="toggleMarketReviewDate(item.date)"
                                         @keydown.space.prevent="toggleMarketReviewDate(item.date)">
                                        <div class="market-review-date-item-date">{{ item.date }}</div>
                                        <div class="market-review-date-item-meta">
                                            <span>赚钱 <b :class="(item.summary && item.summary.money_effect > 0) ? 'is-rise' : ((item.summary && item.summary.money_effect < 0) ? 'is-fall' : '')">{{ fmtPct(item.summary && item.summary.money_effect) }}</b></span>
                                            <span>情绪 <b :class="(item.summary && item.summary.emotion_score != null && item.summary.emotion_score >= 0.8) ? 'meta-emotion-hot' : ((item.summary && item.summary.emotion_score != null && item.summary.emotion_score < 0.6) ? 'meta-emotion-cold' : '')">{{ fmtEmotion(item.summary && item.summary.emotion_score) }}</b></span>
                                            <span>涨停 <b>{{ item.summary && item.summary.zt_count != null ? item.summary.zt_count : '—' }}</b></span>
                                        </div>
                                    </div>
                                    </template>
                                </qc-virtual-list>
                            </div>
                            <div class="split-divider" data-split-resize></div>
                            <!-- 右: 内容 (列表 / 详情) -->
                            <div class="market-review-split-content">
                            <!-- ===== 列表视图 ===== -->
                            <template v-if="!selectedReviewDate">
                                <qc-state-panel v-if="marketReviewLoading" type="loading"></qc-state-panel>
                                <qc-state-panel v-else-if="marketReviewError" type="error" title="复盘列表加载失败"
                                    :desc="t('state.descNetwork')" @retry="loadMarketReviews"></qc-state-panel>
                                <qc-state-panel v-else-if="!marketReviews.length" type="empty" icon="file-text" title="暂无市场复盘"
                                    desc="尚未生成任何市场复盘报告" action-text="刷新数据" action-key="refresh" @retry="loadMarketReviews"></qc-state-panel>
                                <div v-else>
                                    <div class="flex-wrap mb-4">
                                        <div class="stat-card"><div class="stat-icon info"><qc-icon name="file-text" :size="18" /></div><div class="stat-label">复盘总数</div><div class="stat-value">{{ marketReviews.length }}</div></div>
                                        <div class="stat-card"><div class="stat-icon success"><qc-icon name="calendar" :size="18" /></div><div class="stat-label">最新复盘</div><div class="stat-value stat-value-lg">{{ marketReviews[0] ? marketReviews[0].date : '—' }}</div></div>
                                    </div>
                                    <!-- 6.3.1 (T-6.3.1.2): 复盘列表逐交易日累积可超 200 行 → 虚拟滚动 (行高常量 60px, 见 themes.css) -->
                                    <qc-virtual-list class="market-review-list market-review-list-vlist" :items="marketReviews" :row-height="60" :aria-label="t('a11y.dailyReviewList')">
                                        <template #default="{ item }">
                                        <div class="market-review-row"
                                             tabindex="0" role="button" :aria-label="t('a11y.viewMarketReview', { date: item.date })"
                                             @click="openMarketReview(item.date)"
                                             @keydown.enter.prevent="keyClick($event)" @keydown.space.prevent="keyClick($event)">
                                            <div class="market-review-row-main">
                                                <span class="market-review-date">{{ item.date }}</span>
                                                <span class="market-review-badge market-review-ai-badge">AI 解读</span>
                                                <span v-for="(src, i) in marketReviewSrcEntries(item.data_sources)" :key="i"
                                                      class="market-review-src" :class="{ 'is-unavailable': src.unavailable }">
                                                    {{ src.label }} {{ src.value }}
                                                </span>
                                            </div>
                                            <span class="market-review-arrow">›</span>
                                        </div>
                                        </template>
                                    </qc-virtual-list>
                                </div>
                            </template>

                        <!-- ===== 详情视图 ===== -->
                        <template v-else>
                            <div class="market-review-detail-head">
                                <el-button size="small" @click="backToMarketReviewList">返回列表</el-button>
                                <span class="market-review-detail-date">{{ selectedReviewDate }}</span>
                            </div>
                            <qc-state-panel v-if="marketReviewDetailLoading" type="loading"></qc-state-panel>
                            <qc-state-panel v-else-if="marketReviewDetailError" type="error" title="复盘详情加载失败"
                                :desc="t('state.descNetwork')" @retry="loadMarketReviewDetail(selectedReviewDate)"></qc-state-panel>
                            <template v-else-if="marketReviewDetail">
                                <!-- ① 三大指数表现 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">三大指数表现</div>
                                    <div v-if="marketReviewDetail.market && marketReviewDetail.market.indexes && marketReviewDetail.market.indexes.length" class="market-review-index-grid">
                                        <div v-for="idx in marketReviewDetail.market.indexes" :key="idx.code" class="market-review-index-card">
                                            <div class="market-review-index-name">{{ idx.name }}</div>
                                            <div class="market-review-index-close">{{ idx.close != null ? Number(idx.close).toFixed(2) : '--' }}</div>
                                            <div class="market-review-index-chg" :class="marketReviewChgClass(idx.pct_chg)">{{ marketReviewChgText(idx.pct_chg) }}</div>
                                        </div>
                                    </div>
                                    <div v-else class="market-review-unavailable">指数数据不可达</div>
                                </div>

                                <!-- ② 领涨 / 领跌板块 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">板块表现</div>
                                    <div class="market-review-sector-grid">
                                        <div class="market-review-sector-col">
                                            <div class="market-review-sector-col-title up">领涨板块</div>
                                            <div v-if="marketReviewDetail.sectors && marketReviewDetail.sectors.leader && marketReviewDetail.sectors.leader.length" class="market-review-sector-list">
                                                <div v-for="s in marketReviewDetail.sectors.leader.slice(0, 3)" :key="s.name" class="market-review-sector-row">
                                                    <span class="market-review-sector-name">{{ s.name }}</span>
                                                    <span class="market-review-sector-chg" :class="marketReviewChgClass(s.pct_chg)">{{ marketReviewChgText(s.pct_chg) }}</span>
                                                </div>
                                            </div>
                                            <div v-else class="market-review-unavailable">板块数据不可达</div>
                                        </div>
                                        <div class="market-review-sector-col">
                                            <div class="market-review-sector-col-title down">领跌板块</div>
                                            <div v-if="marketReviewDetail.sectors && marketReviewDetail.sectors.laggard && marketReviewDetail.sectors.laggard.length" class="market-review-sector-list">
                                                <div v-for="s in marketReviewDetail.sectors.laggard.slice(0, 3)" :key="s.name" class="market-review-sector-row">
                                                    <span class="market-review-sector-name">{{ s.name }}</span>
                                                    <span class="market-review-sector-chg" :class="marketReviewChgClass(s.pct_chg)">{{ marketReviewChgText(s.pct_chg) }}</span>
                                                </div>
                                            </div>
                                            <div v-else class="market-review-unavailable">板块数据不可达</div>
                                        </div>
                                    </div>
                                </div>

                                <!-- ③ 资金流向 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">资金流向</div>
                                    <div v-if="marketReviewDetail.moneyflow && marketReviewDetail.moneyflow.detail && marketReviewDetail.moneyflow.detail !== '数据不可达'" class="market-review-text">
                                        {{ marketReviewDetail.moneyflow.detail }}
                                    </div>
                                    <div v-else class="market-review-unavailable">资金流向数据不可达</div>
                                </div>

                                <!-- ④ 涨跌家数 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">市场情绪</div>
                                    <div v-if="marketReviewDetail.sentiment && marketReviewDetail.sentiment.up_down" class="market-review-updown">
                                        <span class="market-review-updown-item up">上涨 {{ marketReviewDetail.sentiment.up_down.up }} 家</span>
                                        <span class="market-review-updown-item down">下跌 {{ marketReviewDetail.sentiment.up_down.down }} 家</span>
                                    </div>
                                    <div v-else class="market-review-text muted">{{ (marketReviewDetail.sentiment && marketReviewDetail.sentiment.note) || '涨跌家数暂缺' }}</div>
                                </div>

                                <!-- ⑤ AI 解读 -->
                                <div class="market-review-section">
                                    <div class="market-review-section-title">AI 解读</div>
                                    <div class="market-review-ai-summary">{{ marketReviewDetail.ai_summary || '暂无解读' }}</div>
                                </div>
                            </template>
                            </template>
                            </div><!-- /.market-review-split-content -->
                            </div><!-- /.market-review-split -->
                    </div>

                    <!-- v7.11 (FR-7.11-2): 形态匹配实验室 — 消费 /api/pattern/* (v7.6 交付域的前端入口) -->
                    <div v-else-if="currentSubPage === 'pattern-lab'" class="card">
                        <qc-pattern-lab></qc-pattern-lab>
                    </div>

                    <!-- v7.11 (FR-7.11-3): 策略市场 — 消费 /api/marketplace/* (v7.10 交付域的前端入口) -->
                    <div v-else-if="currentSubPage === 'marketplace'" class="card">
                        <qc-marketplace-panel></qc-marketplace-panel>
                    </div>
                </div>`;window.__quantModules=window.__quantModules||{};window.__quantModules.researchPage=window.__quantModules.researchPage||{};window.__quantModules.researchPage.view=window.__quantModules.researchPage.part1+window.__quantModules.researchPage.part2;(function(){const{ref:r,computed:o,watch:y,inject:$}=Vue;window.__quantComponents=window.__quantComponents||{},window.__quantComponents.ResearchPage={name:"qc-research-page",template:window.__quantModules.researchPage.view,setup(){const w=$("qcState"),T=window.__quantModules&&window.__quantModules.researchLexicon||{sid:function(e){return e},status:function(e){return e},mode:function(e){return e},engine:function(e){return e},factor:function(e,t){return t||e},factorWithCategory:function(e,t,c){return(c||e)+"（"+(t||"")+"）"}},A=Vue.ref(!1),D=Vue.ref(!1),C=Object.create(null);function M(e){return C[e]||(C[e]={n:0}),C[e]}const E=15e3;async function P(e,t,c){var x=typeof AbortController<"u"?new AbortController:null,be=null,wt=Object.assign({},t||{});x&&(wt.signal=x.signal,be=setTimeout(function(){try{x.abort()}catch{}},E));try{var ss=await fetch(e,wt);return await ss.json()}finally{be&&clearTimeout(be)}}function j(e){return!!(e&&(e.name==="AbortError"||e.code===20))}if(!w)return{};const W=r(localStorage.getItem("quant_strategy_mode")==="custom"?"custom":"template"),U=w.workbenchTab||r("manage"),te=r("run");function ae(e){W.value=e;try{localStorage.setItem("quant_strategy_mode",e)}catch{}U.value="manage",w.currentSubPage.value="strategy-workbench"}const O=r([]),X=r(!1),K=r(!1),B=r(""),p=r(""),g=r(""),_=r({}),L=r(!1),F=r(""),q=r(""),J=r([]),I=r([]),z=r(""),Z=r(""),oe=r(!0),se=r(!0),fe=r("20:00"),de=r("default"),re=r(!1),V=r(""),le=o(function(){return O.value.find(function(e){return e.id===g.value})||null});async function N(e,t){t=t||{},t.headers=Object.assign({},t.headers||{});const c=localStorage.getItem("quant_token")||"";return c&&(t.headers.Authorization="Bearer "+c),fetch(e,t)}async function he(){const e=M("strategies"),t=++e.n;X.value=!0,K.value=!1,B.value="",p.value="";try{const c=await P("/api/strategies",{headers:ce()});if(t!==e.n)return;let x=null;Array.isArray(c)?x=c:c&&Array.isArray(c.strategies)?(x=c.strategies,c.warn&&(p.value=String(c.warn))):(K.value=!0,B.value=c&&c.detail?String(c.detail):"策略列表加载失败（接口返回异常）"),x!==null&&(O.value=x,O.value.length&&!g.value&&(g.value=O.value[0].id,ue()))}catch(c){if(t!==e.n)return;console.error("[research] 策略列表加载失败:",c),K.value=!0,B.value=j(c)?"策略列表请求超时（15s），请检查后端服务后重试":"策略列表加载失败: "+(c&&c.message||"网络错误")}finally{X.value=!1}}function ue(){const e=le.value;e&&(_.value={},e.schema.forEach(function(t){_.value[t.key]=t.default}),q.value="",we(),Q(),me())}async function Q(){if(!g.value){I.value=[];return}try{const e=await N("/api/strategies/"+g.value+"/profiles").then(function(t){return t.json()});I.value=e&&e.data&&e.data.profiles||[],z.value=""}catch(e){console.error("[research] 方案列表加载失败:",e),I.value=[]}}async function ve(){A.value=!0;const e=(Z.value||"").trim();if(!e){window._core&&window._core.showToast("请输入方案名称");return}try{const t=await N("/api/strategies/"+g.value+"/profiles",{method:"POST",body:JSON.stringify({name:e,params:_.value})}).then(function(c){return c.json()});if(t&&t.detail){window._core&&window._core.showToast(String(t.detail));return}Z.value="",await Q(),window._core&&window._core.showToast("方案已保存")}catch(t){console.error("[research] 方案保存失败:",t),window._core&&window._core.showToast("方案保存失败")}}function ge(){const e=I.value.find(function(t){return t.id===z.value});e&&(Object.keys(e.params||{}).forEach(function(t){_.value[t]=e.params[t]}),window._core&&window._core.showToast("已应用方案: "+e.name))}async function Re(){if(z.value)try{await N("/api/strategies/"+g.value+"/profiles/"+z.value,{method:"DELETE"}).then(function(e){return e.json()}),await Q(),window._core&&window._core.showToast("方案已删除")}catch(e){console.error("[research] 方案删除失败:",e)}}async function me(){try{const e=await N("/api/strategies/governance").then(function(x){return x.json()}),c=(e&&e.data&&e.data.strategies||{})[g.value]||{};oe.value=c.enabled!==!1,fe.value=c.schedule||"20:00",de.value=c.universe==="all"?"all":"default",se.value=c.show_in_calendar!==!1,V.value=c.last_holdings||""}catch(e){console.error("[research] 纳管状态加载失败:",e)}}async function ee(){try{await N("/api/strategies/governance",{method:"PUT",body:JSON.stringify({strategies:function(){const e={};return e[g.value]={enabled:oe.value,schedule:fe.value,universe:de.value,show_in_calendar:se.value},e}()})}).then(function(e){return e.json()}),window._core&&window._core.showToast("纳管设置已更新")}catch(e){console.error("[research] 纳管更新失败:",e)}}async function Se(){if(g.value){re.value=!0;try{const e=await N("/api/strategies/"+g.value+"/run-once",{method:"POST",body:JSON.stringify({as_of:F.value||void 0})}).then(function(t){return t.json()});if(e&&e.detail){window._core&&window._core.showToast(String(e.detail));return}window._core&&window._core.showToast("持仓已生成"),await me()}catch(e){console.error("[research] run-once 失败:",e),window._core&&window._core.showToast("持仓生成失败")}finally{re.value=!1}}}function G(){V.value&&window.open(V.value.replace(/\./g,"/").replace(/^\/?home\/evergreen\/dsh-workspace\/quant-calendar-ops\//,"/api/static/"),"_blank")}function ye(){const e=le.value;if(!e)return;const t=(Z.value||"").trim()||e.name+"-副本";Me(t,Object.assign({},_.value)),window._core&&window._core.showToast("已复制为副本方案: "+t)}async function Me(e,t){try{await N("/api/strategies/"+g.value+"/profiles",{method:"POST",body:JSON.stringify({name:e,params:t})}).then(function(c){return c.json()}),await Q()}catch(c){console.error("[research] 副本保存失败:",c)}}async function we(){const e=M("runs"),t=++e.n;if(g.value)try{const c=await P("/api/strategies/"+g.value+"/runs?limit=5",{headers:ce()});if(t!==e.n)return;J.value=Array.isArray(c)?c:[]}catch(c){if(t!==e.n)return;console.error("[research] 运行记录加载失败:",c),J.value=[]}}const _e=2e3,l=12e4;async function n(e,t){const c=Date.now();for(;Date.now()-c<l;){await new Promise(function(x){setTimeout(x,_e)});try{const x=await N("/api/strategies/"+e+"/runs/"+t).then(function(be){return be.json()});if(x&&x.status&&x.status!=="running")return x}catch{}}return{status:"timeout",detail:"运行超时(120s), 请稍后在运行记录中查看结果"}}const v=r([]);async function f(){if(g.value){L.value=!0;try{const e=await N("/api/strategies/"+g.value+"/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({params:_.value,as_of:F.value||void 0})}).then(function(t){return t.json()});if(e&&e.detail)ElementPlus.ElMessage.error(w.t("msg.runFailed",{msg:e.detail}));else if(e&&e.status==="running"&&e.id){ElementPlus.ElMessage.info("策略运行已启动, 请稍候…");const t=await n(g.value,e.id);t.status==="success"?(v.value=t.summary&&t.summary.symbols||[],ElementPlus.ElMessage.success(w.t("msg.runDone",{n:t.summary&&t.summary.symbols&&t.summary.symbols.length||0}))):t.status==="timeout"?ElementPlus.ElMessage.warning(t.detail):ElementPlus.ElMessage.error(w.t("msg.runFailed",{msg:t.error||t.detail||"运行失败"})),we()}else e&&e.status==="success"?we():ElementPlus.ElMessage.error(w.t("msg.runFailed",{msg:JSON.stringify(e)}))}catch(e){console.error("[research] 策略运行失败:",e),ElementPlus.ElMessage.error(w.t("msg.runFailed",{msg:e.message}))}finally{L.value=!1}}}const u=r("");function b(e){u.value=u.value===e?"":e}async function h(){if(g.value)try{const e=Object.keys(_.value).map(function(c){return encodeURIComponent(c)+"="+encodeURIComponent(_.value[c])}).join("&"),t=await N("/api/strategies/"+g.value+"/ptrade-code?"+e).then(function(c){return c.json()});t&&t.code?q.value=t.code:ElementPlus.ElMessage.error(w.t("msg.exportFailed",{msg:t.detail||JSON.stringify(t)}))}catch(e){console.error("[research] PTrade 导出失败:",e),ElementPlus.ElMessage.error(w.t("msg.exportFailed",{msg:e.message}))}}function Y(){if(!q.value)return;const e=document.createElement("textarea");e.value=q.value,document.body.appendChild(e),e.select();try{document.execCommand("copy")}catch{}document.body.removeChild(e)}const H=window.__quantModules.researchPage.marketReview.create({ref:r,seqOf:M,authHeaders:ce}),{marketReviews:Fe,marketReviewLoading:Oe,marketReviewError:Ve,selectedReviewDate:ze,marketReviewDetail:He,marketReviewDetailLoading:Je}=H,{marketReviewDetailError:Le,loadMarketReviews:Ee,openMarketReview:Pe,toggleMarketReviewDate:$e,backToMarketReviewList:a,loadMarketReviewDetail:i}=H,{marketReviewChgClass:s,marketReviewChgText:d,marketReviewSrcEntries:m,fmtPct:k,fmtEmotion:Ue}=H,ie=window.__quantModules.researchPage.factor.create({ref:r,seqOf:M,withAuth:N,authHeaders:ce,activeStrategyId:g,paramValues:_,activeStrategy:le,lastRunSymbols:v}),{factorKey:bt,factorIcLoading:ht,factorLayerLoading:_t,factorIcReport:kt,factorLayerResult:xt,factorOptions:qt}=ie,{runFactorIc:Rt,runFactorLayer:St,factorDetail:Mt,factorDetailLoading:zt,runFactorDetail:Ct,sweepGrid:Et}=ie,{sweepResult:Pt,sweepMessage:Tt,sweepLoading:Dt,sweepStability:Ot,runSweep:Lt}=ie,{factorRange:It,factorIcDegraded:Nt,factorLayerDegraded:At,factorDetailDegraded:jt,sweepDegraded:Bt}=ie,{factorGroupedOptions:Ft,applySweepTemplate:Vt}=ie,{renderFactorIcChart:Ht,renderFactorLayerChart:Jt}=ie,{scoreCode:$t,scoreDims:Ut,scoreConfigDims:Kt,scoreWeights:Gt,scoreVeto:Yt,scoreVetoReason:Wt}=ie,{scoreAutoLoading:Xt,scoreAutoMsg:Zt,prefillFromRun:Qt,autoEstimateDims:ea}=ie,{scoreLoading:ta,scoreError:aa,scoreResult:sa,scoreTopN:ra,scoreDimLabel:la,scoreDimRows:ia}=ie,{scoreRadarAxes:na,scoreRadarPolygon:ca,loadScoreConfig:ct,runScore:oa,exportScore:da,factorSelectOptions:ua}=ie,Ie=window.__quantModules.researchPage.history.create({seqOf:M,state:w,workbenchTab:U}),{researchHistory:va,researchHistoryLoading:ma,researchHistoryError:pa,researchHistoryType:fa,researchHistorySelected:ga,researchDetailId:ya}=Ie,{researchCompareRows:wa,researchCompareLoading:ba,researchExportLoading:ha,researchTypeLabel:_a,researchSubjectLabel:ka,goShortterm:xa,openResearchHistory:qa}=Ie,{loadResearchHistory:ke,exportResearchHistory:Ra,toggleResearchSelect:Sa,toggleResearchDetail:Ma,runResearchCompare:za,deleteResearchHistory:Ca}=Ie,{overviewCompareRows:Ea,overviewCompareLoading:Pa,loadOverviewCompare:ot,goBacktestFor:Ta,strategyOverview:Da,strategyOverviewLoading:Oa,strategyOverviewError:La,strategyOverviewDegraded:Ia,overviewKeyword:Na,overviewSortKey:Aa,overviewOnlyEnabled:ja,strategyCardRows:Ba,loadStrategyOverview:dt,strategyStatusText:Fa,openStrategyManageFor:Va}=Ie;y(function(){return w.currentPage.value+"/"+w.currentSubPage.value},function(e){e==="research/research-overview"&&(he(),Ee(),Xe(),rt(),ke(),ot()),e==="research/research-history"&&ke(),e==="research/strategy-workbench"&&(dt(),w.loadBacktestStrategies&&w.loadBacktestStrategies(),w.refreshBacktestRange&&w.refreshBacktestRange()),(e==="research/market-review"||e==="shortterm/market-review")&&!ze.value&&Ee(),e==="research/quant-research"&&(he(),ct()),e==="research/backtest-history"&&Be()},{immediate:!0}),y(te,function(e){e==="factor"&&Vue.nextTick(function(){Ht(),Jt()})});const Ke=r([]),ne=r(null),pe=r(null),ut=r(null),Ce=r(""),Ge=r(!1),Te=r(!1),R=r(""),Ye=r(""),We=r("");function ce(){const e=localStorage.getItem("quant_token")||"";return e?{Authorization:"Bearer "+e,"Content-Type":"application/json"}:{"Content-Type":"application/json"}}async function Xe(){const e=M("variants"),t=++e.n;try{const c=await P("/api/strategies/variants",{headers:ce()});if(t!==e.n)return;Ke.value=c&&c.data&&c.data.variants||[]}catch(c){if(t!==e.n)return;console.error("[i3a] 加载 variants 失败:",c),Ke.value=[]}}async function Ha(){if(!g.value){R.value="请先在量化研究选择母本策略";return}Te.value=!0,R.value="";try{const e=await fetch("/api/strategies/"+g.value+"/clone",{method:"POST",headers:ce(),body:JSON.stringify({name:(Z.value||"").trim()||void 0,params:Object.assign({},_.value)})}).then(function(c){return c.json()});if(e&&e.detail){R.value=String(e.detail);return}const t=e&&e.data;t&&t.sid&&(ne.value=t.sid,R.value="已复制为新策略: "+t.name,await Xe(),await Ne(t.sid))}catch(e){console.error("[i3a] 复制失败:",e),R.value="复制失败: "+e.message}finally{Te.value=!1}}async function Ja(e){ne.value=e,R.value="",Ce.value="",await Ne(e)}async function Ne(e){try{const t=await fetch("/api/strategies/"+e+"/selection-spec",{headers:ce()}).then(function(c){return c.json()});t&&t.data&&t.data.spec&&(pe.value=Object.assign({},t.data.spec),ut.value=t.data.fields,Ye.value=(t.data.spec.industry_scope||[]).join(","),We.value=(t.data.spec.market_cap_range||[]).join(","))}catch(t){console.error("[i3a] 加载 spec 失败:",t)}}async function $a(){if(D.value=!0,!(!ne.value||!pe.value))try{pe.value.industry_scope=Ye.value?Ye.value.split(/[,，]/).map(function(t){return t.trim()}).filter(Boolean):[],pe.value.market_cap_range=We.value?We.value.split(/[,，]/).map(Number).filter(function(t){return!isNaN(t)}):[];const e=await fetch("/api/strategies/"+ne.value+"/selection-spec",{method:"PUT",headers:ce(),body:JSON.stringify({spec:pe.value})}).then(function(t){return t.json()});e&&e.data&&e.data.spec&&(pe.value=e.data.spec,R.value="SelectionSpec 已保存")}catch(e){console.error("[i3a] 保存 spec 失败:",e),R.value="保存失败"}}async function Ua(){if(!ne.value){R.value="请先选择/创建微调策略";return}Te.value=!0,R.value="";try{const e=await fetch("/api/strategies/"+ne.value+"/run-once",{method:"POST",headers:ce(),body:"{}"}).then(function(t){return t.json()});R.value=e&&e.detail?String(e.detail):"持仓已生成: "+(e&&e.data&&e.data.symbols||0)+" 只"}catch(e){console.error("[i3a] run-once 失败:",e),R.value="生成持仓失败"}finally{Te.value=!1}}async function Ka(){if(!ne.value){R.value="请先选择/创建微调策略";return}pe.value||await Ne(ne.value),Ge.value=!0,R.value="";try{const e=await fetch("/api/strategies/"+ne.value+"/ai-trade-code",{method:"POST",headers:ce(),body:JSON.stringify({spec:pe.value})}).then(function(t){return t.json()});if(e&&e.detail){R.value=String(e.detail);return}e&&e.data&&(Ce.value=e.data.code||"",e.data.api_errors&&e.data.api_errors.length?R.value="生成成功(含 API 校验告警 "+e.data.api_errors.length+" 条)":R.value="AI 交易码已生成, 已通过矩阵内校验")}catch(e){console.error("[i3a] AI 交易码失败:",e),R.value="AI 生成失败: "+e.message}finally{Ge.value=!1}}function Ga(){if(Ce.value)if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(Ce.value).then(function(){R.value="代码已复制"});else{const e=document.createElement("textarea");e.value=Ce.value,document.body.appendChild(e),e.select(),document.execCommand("copy"),document.body.removeChild(e),R.value="代码已复制"}}const vt=r(""),Ze=r(""),Qe=r([]),xe=r(""),qe=r(""),S=r(""),et=r(null),tt=r(!1),at=r(!1),st=r(!1);function Ae(){const e=localStorage.getItem("quant_token")||"";return e?{Authorization:"Bearer "+e,"Content-Type":"application/json"}:{"Content-Type":"application/json"}}async function rt(){const e=M("customs"),t=++e.n;try{const c=await P("/api/strategies/custom",{headers:Ae()});if(t!==e.n)return;Qe.value=c&&c.data&&c.data.customs||[]}catch(c){if(t!==e.n)return;console.error("[i3b] 加载自定义策略失败:",c),Qe.value=[]}}async function Ya(){if(!Ze.value.trim()){S.value="请描述策略思路";return}tt.value=!0,S.value="";try{const e=await fetch("/api/strategies/custom",{method:"POST",headers:Ae(),body:JSON.stringify({name:vt.value.trim()||"自定义策略",prompt:Ze.value})}).then(function(t){return t.json()});if(e&&e.detail){S.value=String(e.detail);return}e&&e.data&&(qe.value=e.data.code||"",S.value="AI 代写成功: "+e.data.sid+(e.data.api_errors&&e.data.api_errors.length?" (API 告警 "+e.data.api_errors.length+" 条)":" (校验通过)"),await rt())}catch(e){console.error("[i3b] AI 代写失败:",e),S.value="AI 代写失败: "+e.message}finally{tt.value=!1}}async function Wa(){if(xe.value)try{const e=await fetch("/api/strategies/custom/"+xe.value+"/code",{headers:Ae()}).then(function(t){return t.json()});e&&e.data&&(qe.value=e.data.code||"",S.value="")}catch(e){console.error("[i3b] 读取代码失败:",e)}}async function Xa(){if(!xe.value){S.value="请先选择自定义策略";return}const e=window.__quantModules&&window.__quantModules.researchJobs;if(!e){S.value="任务客户端未加载, 请刷新页面";return}at.value=!0,S.value="";try{const t=await e.run("custom_backtest",{sid:xe.value,body:{}},function(c,x){S.value=x||"回测中 "+c+"%"});t&&t.data?(et.value=t.data,S.value="回测完成"):S.value=t&&t.detail||"回测失败"}catch(t){console.error("[i3b] 回测失败:",t),S.value=t.cancelled?"已取消":"回测失败: "+t.message}finally{at.value=!1}}async function Za(){if(!xe.value){S.value="请先选择自定义策略";return}st.value=!0,S.value="";try{const e=await fetch("/api/strategies/custom/"+xe.value+"/ai-optimize",{method:"POST",headers:Ae(),body:JSON.stringify({backtest:et.value})}).then(function(t){return t.json()});if(e&&e.detail){S.value=String(e.detail);return}e&&e.data&&(qe.value=e.data.code||"",S.value="AI 优化完成"+(e.data.api_errors&&e.data.api_errors.length?" (API 告警 "+e.data.api_errors.length+" 条)":" (校验通过)"))}catch(e){console.error("[i3b] AI 优化失败:",e),S.value="AI 优化失败: "+e.message}finally{st.value=!1}}function Qa(){if(qe.value)if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(qe.value).then(function(){S.value="代码已复制"});else{const e=document.createElement("textarea");e.value=qe.value,document.body.appendChild(e),e.select(),document.execCommand("copy"),document.body.removeChild(e),S.value="代码已复制"}}const lt=Vue.ref([]),it=Vue.ref(!1),nt=Vue.ref(!1),mt=Vue.ref(30),je=Vue.ref([]),pt=Vue.ref(!1);function ft(){const e=window.__quantModules&&window.__quantModules.core||{};return typeof e.authHeaders=="function"?e.authHeaders():{}}function De(){return window.ElementPlus||{}}async function gt(e){if(!De().ElMessageBox)return!1;try{return await De().ElMessageBox.confirm(e,"确认删除",{type:"warning"}),!0}catch{return!1}}function yt(e){De().ElMessage&&De().ElMessage.error&&De().ElMessage.error(e)}function es(e){const t=e?lt.value.filter(function(c){return c.id&&!c.legacy}).map(function(c){return c.id}):[];je.value=t}async function ts(e){if(!(!e||!e.id||e.legacy)&&await gt("确定删除该条回测结果？删除后不可恢复。"))try{const t=await P("/api/strategies/research-history/"+encodeURIComponent(e.id),{method:"DELETE",headers:ft()});if(!t||!t.deleted)throw new Error(t&&t.detail||"删除失败");await Be(),typeof ke=="function"&&await ke()}catch(t){console.error("[backtest] 删除失败:",t),yt("删除失败: "+t.message)}}async function as(){const e=(je.value||[]).slice(0,50);if(e.length&&await gt("确定删除选中的 "+e.length+" 条回测结果？删除后不可恢复。"))try{if(!await P("/api/strategies/research-history/batch-delete",{method:"POST",headers:ft(),body:JSON.stringify({ids:e})}))throw new Error("删除失败");je.value=[],pt.value=!1,await Be(),typeof ke=="function"&&await ke()}catch(t){console.error("[backtest] 批量删除失败:",t),yt("批量删除失败: "+t.message)}}async function Be(){const e=M("btHistory"),t=++e.n;it.value=!0,nt.value=!1;try{const c=window.__quantModules&&window.__quantModules.core||{},x=typeof c.authHeaders=="function"?c.authHeaders():{},be=await P("/api/backtest/history?days="+mt.value,{headers:x});if(t!==e.n)return;lt.value=be&&be.data||[]}catch(c){if(t!==e.n)return;console.error("[backtest] 回测历史加载失败:",c),nt.value=!0}finally{it.value=!1}}return{...w,strategyManageMode:W,openStrategyManage:ae,workbenchTab:U,qrTab:te,btHistory:lt,btHistoryLoading:it,btHistoryError:nt,btHistoryDays:mt,loadBtHistory:Be,btHistorySelected:je,btAllSelected:pt,toggleBtSelectAll:es,deleteBtHistory:ts,batchDeleteBtHistory:as,researchHistory:va,researchHistoryLoading:ma,researchHistoryError:pa,researchHistoryType:fa,researchHistorySelected:ga,researchDetailId:ya,researchCompareRows:wa,researchCompareLoading:ba,researchTypeLabel:_a,researchSubjectLabel:ka,goShortterm:xa,openResearchHistory:qa,loadResearchHistory:ke,researchExportLoading:ha,exportResearchHistory:Ra,toggleResearchSelect:Sa,toggleResearchDetail:Ma,runResearchCompare:za,deleteResearchHistory:Ca,marketReviews:Fe,marketReviewLoading:Oe,marketReviewError:Ve,selectedReviewDate:ze,marketReviewDetail:He,marketReviewDetailLoading:Je,marketReviewDetailError:Le,loadMarketReviews:Ee,openMarketReview:Pe,toggleMarketReviewDate:$e,backToMarketReviewList:a,loadMarketReviewDetail:i,marketReviewChgClass:s,marketReviewChgText:d,marketReviewSrcEntries:m,fmtPct:k,fmtEmotion:Ue,strategies:O,strategiesLoading:X,strategiesError:K,strategiesErrorText:B,strategiesWarn:p,activeStrategyId:g,activeStrategy:le,paramValues:_,strategyRunning:L,ptradeCode:q,strategyRuns:J,savingProfile:A,variantSaving:D,loadStrategies:he,onStrategyChange:ue,runActiveStrategy:f,exportActivePtradeCode:h,copyPtradeCode:Y,profiles:I,profileSelect:z,profileName:Z,loadProfiles:Q,saveProfile:ve,applyProfile:ge,deleteProfile:Re,govEnabled:oe,govSchedule:fe,govUniverse:de,govRunning:re,lastHoldings:V,LX:T,loadGov:me,updateGov:ee,runOnceActive:Se,openLastHoldings:G,cloneStrategy:ye,govShowCalendar:se,factorKey:bt,factorIcLoading:ht,factorLayerLoading:_t,factorIcReport:kt,factorLayerResult:xt,factorOptions:qt,runFactorIc:Rt,runFactorLayer:St,factorDetail:Mt,factorDetailLoading:zt,runFactorDetail:Ct,variants:Ke,variantSelected:ne,variantSpec:pe,specFields:ut,aiCode:Ce,aiCodeLoading:Ge,variantBusy:Te,variantMsg:R,loadVariants:Xe,cloneNewStrategy:Ha,selectVariant:Ja,loadVariantSpec:Ne,saveVariantSpec:$a,runVariantOnce:Ua,genVariantAiCode:Ka,copyVariantCode:Ga,customName:vt,customPrompt:Ze,customs:Qe,customSelected:xe,customCode:qe,customMsg:S,customBtResult:et,customGenLoading:tt,customBtLoading:at,customOptLoading:st,loadCustoms:rt,genCustomCode:Ya,loadCustomCode:Wa,runCustomBacktest:Xa,runCustomOptimize:Za,copyCustomCode:Qa,sweepGrid:Et,sweepResult:Pt,sweepMessage:Tt,sweepLoading:Dt,sweepStability:Ot,runSweep:Lt,factorRange:It,factorIcDegraded:Nt,factorLayerDegraded:At,factorDetailDegraded:jt,sweepDegraded:Bt,factorGroupedOptions:Ft,applySweepTemplate:Vt,expandedRunId:u,toggleRunDetail:b,scoreCode:$t,scoreDims:Ut,scoreConfigDims:Kt,scoreWeights:Gt,scoreVeto:Yt,scoreVetoReason:Wt,scoreLoading:ta,scoreError:aa,scoreResult:sa,scoreTopN:ra,scoreDimLabel:la,scoreDimRows:ia,scoreRadarAxes:na,scoreRadarPolygon:ca,loadScoreConfig:ct,runScore:oa,exportScore:da,factorSelectOptions:ua,lastRunSymbols:v,scoreAutoLoading:Xt,scoreAutoMsg:Zt,prefillFromRun:Qt,autoEstimateDims:ea,overviewCompareRows:Ea,overviewCompareLoading:Pa,loadOverviewCompare:ot,goBacktestFor:Ta,strategyOverview:Da,strategyOverviewLoading:Oa,strategyOverviewError:La,strategyOverviewDegraded:Ia,overviewKeyword:Na,overviewSortKey:Aa,overviewOnlyEnabled:ja,strategyCardRows:Ba,loadStrategyOverview:dt,strategyStatusText:Fa,openStrategyManageFor:Va}}}})();
