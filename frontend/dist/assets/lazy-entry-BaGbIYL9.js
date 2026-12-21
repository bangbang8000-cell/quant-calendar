import"./index-Ccz98XJY.js";import"./vendor-vue-C_pVD_qU.js";import"./vendor-ep-gaGe0CNY.js";import"./vendor-lucide-BR0fGNY-.js";(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.researchPage=window.__quantModules.researchPage||{},window.__quantModules.researchPage.marketReview={create:function(r){const{ref:o,seqOf:b,authHeaders:V}=r,g=o([]),D=o(!1),I=o(!1),P=o(""),E=o(null),C=o(!1),z=o(!1);async function T(){const p=b("marketReviews"),O=++p.n;D.value=!0,I.value=!1;try{const S=await fetch("/api/market/reviews?limit=30",{headers:V()}).then(M=>M.json());if(O!==p.n)return;if(S&&S.success){if(g.value=Array.isArray(S.data)?S.data:[],g.value.length&&!P.value){const M=g.value[0].date;P.value=M,J(M)}}else I.value=!0}catch(S){console.error("[market-review] 复盘列表加载失败:",S),I.value=!0}finally{D.value=!1}}function N(p){P.value=p,J(p)}function G(p){P.value===p?Y():N(p)}function j(p){return p==null||isNaN(Number(p))?"—":(Number(p)>=0?"+":"")+Number(p).toFixed(2)+"%"}function le(p){return p==null||isNaN(Number(p))?"—":Number(p).toFixed(2)}function Y(){P.value="",E.value=null,z.value=!1}async function J(p){const O=b("marketReviewDetail"),S=++O.n;C.value=!0,z.value=!1,E.value=null;try{const M=p?"/api/market/review?date="+encodeURIComponent(p):"/api/market/review",f=await fetch(M,{headers:V()}).then(q=>q.json());if(S!==O.n)return;f&&f.success?E.value=f.data:z.value=!0}catch(M){console.error("[market-review] 复盘详情加载失败:",M),z.value=!0}finally{C.value=!1}}function ie(p){return p>0?"up":p<0?"down":"flat"}function X(p){return p==null||isNaN(Number(p))?"—":(p>0?"+":"")+Number(p).toFixed(2)+"%"}function B(p){const O={indexes:"指数",sectors:"板块",moneyflow:"资金",sentiment:"情绪"};return Object.entries(p||{}).map(function(S){const M=S[0],f=S[1],q=!f||f==="unavailable"||f==="数据不可达";return{label:O[M]||M,value:q?"数据不可达":f,unavailable:q}})}return{marketReviews:g,marketReviewLoading:D,marketReviewError:I,selectedReviewDate:P,marketReviewDetail:E,marketReviewDetailLoading:C,marketReviewDetailError:z,loadMarketReviews:T,openMarketReview:N,toggleMarketReviewDate:G,backToMarketReviewList:Y,loadMarketReviewDetail:J,marketReviewChgClass:ie,marketReviewChgText:X,marketReviewSrcEntries:B,fmtPct:j,fmtEmotion:le}}}})();(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.researchPage=window.__quantModules.researchPage||{},window.__quantModules.researchPage.factor={create:function(r){const{ref:o,seqOf:b,withAuth:V,authHeaders:g,activeStrategyId:D,paramValues:I,activeStrategy:P,lastRunSymbols:E}=r,C=window.__quantModules&&window.__quantModules.i18n||{},z=typeof C.t=="function"?C.t:function(a){return String(a)};function T(){return window.__quantModules&&window.__quantModules.researchJobs||null}const N=o("mom20"),G=o(!1),j=o(!1),le=o(null),Y=o(null),J=o(null),ie=o(!1),X=o(!1),B=o(!1),p=o(!1),O=[{name:"mom20",category:"technical"},{name:"pe",category:"valuation"},{name:"pb",category:"valuation"},{name:"turnover20",category:"sentiment"},{name:"capital_flow",category:"capital"}],S={technical:"技术类",valuation:"估值类",sentiment:"情绪类",capital:"资金类",fundamental:"基本面类",score:"综合评分",composite:"综合评分"},M=[{key:"topn",label:"选股数梯度",grid:'{"top_n":[10,20,30,50]}'},{key:"topn_cycle",label:"选股数×调仓周期",grid:'{"top_n":[10,20,30],"rebalance_cycle":[5,10,20]}'},{key:"topn_st",label:"选股数×剔除ST",grid:'{"top_n":[10,20,30],"st_filter":[true,false]}'}];function f(a){const n=M.find(function(s){return s.key===a});n&&(ee.value=n.grid)}function q(){const a={};return J.value&&J.value.length===2&&(a.start_date=J.value[0],a.end_date=J.value[1]),a}let W=null,Z=null;function ne(a){const n=window.__quantModules&&window.__quantModules.charts&&typeof window.__quantModules.charts.ensureEcharts=="function"?window.__quantModules.charts.ensureEcharts:null;if(n)n().then(a).catch(function(){try{a()}catch{}});else try{a()}catch(s){console.error("[factor] echarts 渲染失败",s)}}function _e(){return window.__quantModules&&window.__quantModules.echartsTheme&&typeof window.__quantModules.echartsTheme.getEChartsTheme=="function"?window.__quantModules.echartsTheme.getEChartsTheme():{}}const H={"--text-tertiary":"#999","--qc-primary-500":"#c49b2e","--market-up-text":"#c62828","--market-down-text":"#1b5e20"};function F(a){try{return getComputedStyle(document.documentElement).getPropertyValue(a).trim()||H[a]||""}catch{return H[a]||""}}function Q(a){if(!a)return[];let n=[];return Array.isArray(a)&&a.length&&typeof a[0]=="number"?n=a.map(function(s,u){return["S"+(u+1),s]}):Array.isArray(a)?n=a.map(function(s){return[s.date||s[0],s.value!=null?s.value:s[1]]}):typeof a=="object"&&(n=Object.keys(a).map(function(s){return[s,a[s]]})),n.filter(function(s){return s[0]!=null&&s[1]!=null&&!isNaN(Number(s[1]))}).sort(function(s,u){return String(s[0]).localeCompare(String(u[0]))})}function A(){const a=document.getElementById("factorIcChart"),n=le.value;if(!a||!n)return;const s=Q(n.ic_series);s.length&&ne(function(){W&&(W.dispose(),W=null),W=echarts.init(a),W.setOption(_e());const u=F("--text-tertiary");W.setOption({tooltip:{trigger:"axis",valueFormatter:function(v){return Number(v).toFixed(4)}},grid:{left:56,right:16,top:24,bottom:40},xAxis:{type:"category",data:s.map(function(v){return v[0]}),boundaryGap:!1},yAxis:{type:"value",scale:!0,axisLabel:{formatter:function(v){return Number(v).toFixed(2)}}},dataZoom:[{type:"inside"}],series:[{name:"Rank IC",type:"line",data:s.map(function(v){return Number(v[1])}),smooth:!1,symbol:"circle",symbolSize:4,lineStyle:{width:1.5,color:F("--qc-primary-500")},markLine:{silent:!0,symbol:"none",label:{show:!1},lineStyle:{type:"dashed",color:u},data:[{yAxis:0}]}}]})})}function ye(){const a=document.getElementById("factorLayerChart"),n=Y.value;!a||!n||!Array.isArray(n.layers)||!n.layers.length||ne(function(){Z&&(Z.dispose(),Z=null),Z=echarts.init(a),Z.setOption(_e()),Z.setOption({tooltip:{trigger:"axis",valueFormatter:function(s){return Number(s).toFixed(2)+"%"}},grid:{left:56,right:16,top:24,bottom:40},xAxis:{type:"category",data:n.layers.map(function(s){return"层 "+s.layer})},yAxis:{type:"value",axisLabel:{formatter:function(s){return s+"%"}}},series:[{name:"分层累计收益",type:"bar",data:n.layers.map(function(s){return{value:Number(s.return),itemStyle:{color:Number(s.return)>=0?F("--market-up-text"):F("--market-down-text")}}}),barMaxWidth:48,label:{show:!0,position:"top",formatter:function(s){return Number(s.value).toFixed(2)+"%"}}}]})})}const ee=o('{"top_n":[10,20,30]}'),te=o(null),U=o(""),ce=o(!1),oe=o(null);async function L(){if(!D.value){ElementPlus.ElMessage.warning("请先选择策略");return}let a;try{a=JSON.parse(ee.value)}catch{ElementPlus.ElMessage.error("网格 JSON 格式错误");return}if(!a||Object.keys(a).length===0){ElementPlus.ElMessage.warning("网格不能为空");return}const n=T();if(!n){U.value="任务客户端未加载, 请刷新页面";return}ce.value=!0,te.value=null,U.value="",p.value=!1;try{const s=await n.run("sweep",Object.assign({sid:D.value,param_grid:a},q()),function(u,v){U.value=v||"扫描中 "+u+"%"});s&&Array.isArray(s.results)?(te.value=s.results,U.value="完成 "+s.count+" 组",p.value=!!s.data_degraded,oe.value=s.param_stability||null):U.value=s&&s.detail||"扫描失败"}catch(s){console.error("[sweep]",s),U.value=s.cancelled?"已取消":"扫描失败: "+s.message}finally{ce.value=!1}}async function xe(){const a=b("factorIc"),n=++a.n,s=T();if(!s){ElementPlus.ElMessage.error("任务客户端未加载, 请刷新页面");return}G.value=!0,ie.value=!1;try{const u=await s.run("factor_ic",Object.assign({sid:D.value||"multi_factor",factor_key:N.value,params:I.value||{}},q()));if(n!==a.n)return;const v=u&&u.report?u.report.n1||{}:{};le.value=v,ie.value=!!(u&&u.data_degraded),Vue.nextTick(function(){A()})}catch(u){console.error("[research] 因子IC分析失败:",u),ElementPlus.ElMessage.error(z("msg.factorIcFailed",{msg:u.message}))}finally{G.value=!1}}async function Te(){const a=b("factorLayer"),n=++a.n,s=T();if(!s){ElementPlus.ElMessage.error("任务客户端未加载, 请刷新页面");return}j.value=!0,X.value=!1;try{const u=await s.run("factor_layer",Object.assign({sid:D.value||"multi_factor",factor_key:N.value,params:I.value||{}},q()));if(n!==a.n)return;u&&u.layers?(Y.value=u,X.value=!!u.data_degraded,Vue.nextTick(function(){ye()})):ElementPlus.ElMessage.warning(z("msg.layerBacktest",{msg:u.message||z("msg.noData")}))}catch(u){console.error("[research] 分层回测失败:",u),ElementPlus.ElMessage.error(z("msg.layerBacktestFailed",{msg:u.message}))}finally{j.value=!1}}const ae=o(null),ue=o(!1);async function Re(){const a=b("factorDetail"),n=++a.n,s=T();if(!s){ElementPlus.ElMessage.error("任务客户端未加载, 请刷新页面");return}ue.value=!0,ae.value=null,B.value=!1;try{const u=await s.run("factor_detail",Object.assign({sid:D.value||"multi_factor",factor_key:N.value,params:I.value||{}},q()));if(n!==a.n)return;u&&u.detail?(ae.value=u.detail,B.value=!!u.data_degraded):ElementPlus.ElMessage.warning(z("msg.factorDetail",{msg:u.message||z("msg.noData")}))}catch(u){console.error("[research] 因子详情失败:",u),ElementPlus.ElMessage.error(z("msg.factorDetailFailed",{msg:u.message}))}finally{ue.value=!1}}const ke={technical:"技术面",moneyflow:"资金面",fundamental:"基本面",sector:"板块",event:"事件"},$=o(Object.keys(ke)),Se=o(null),de=o(""),ge=o({technical:null,moneyflow:null,fundamental:null,sector:null,event:null}),De=o(!1),be=o(""),we=o(!1),qe=o(""),me=o(null),Pe=o(10),l=o(!1),i=o("");function d(a){a&&(de.value=String(a))}async function y(){const a=String(de.value||"").trim();if(!(!a||l.value)){l.value=!0,i.value="";try{const n=await fetch("/api/strategies/scores/auto?stock_code="+encodeURIComponent(a),{headers:g()}).then(function(s){return s.json()});if(n&&n.estimates){let s=0;Object.keys(n.estimates).forEach(function(v){const k=n.estimates[v];k!=null&&(ge.value[v]=k,s+=1)});const u=(n.unknown_dims||[]).length;i.value=s>0?"已自动预估 "+s+" 个维度"+(u?", "+u+" 个维度数据不可得保持 unknown":""):"数据不可得, 无法自动预估(请手动填写或稍后重试)",s>0?ElementPlus.ElMessage.success(i.value):ElementPlus.ElMessage.warning(i.value)}else i.value=n&&n.detail||"自动预估失败",ElementPlus.ElMessage.error(i.value)}catch(n){console.error("[score] 自动预估失败",n),i.value="自动预估失败: "+(n.message||n),ElementPlus.ElMessage.error(i.value)}finally{l.value=!1}}}function m(a){return ke[a]||a}async function h(){try{const a=await fetch("/api/strategies/scores/config",{headers:g()}).then(function(n){return n.json()});if(a&&Array.isArray(a.dimensions)&&a.dimensions.length){$.value=a.dimensions.slice();const n={};a.dimensions.forEach(function(s){n[s]=null}),ge.value=n}a&&a.default_weights&&(Se.value=a.default_weights)}catch(a){console.warn("[score] 评分配置不可用, 使用本地兜底维度",a)}}async function w(){we.value=!0,qe.value="",me.value=null;try{const a={};$.value.forEach(function(u){const v=ge.value[u];a[u]=v===""||v===null||v===void 0||isNaN(Number(v))?null:Number(v)});const n={stock_code:String(de.value||"").trim(),dimension_scores:a,veto:!!De.value,veto_reason:be.value||""};Pe.value&&(n.top_n=Number(Pe.value));const s=await fetch("/api/strategies/scores/calculate",{method:"POST",headers:g(),body:JSON.stringify(n)}).then(function(u){return u.json()});s&&s.total_score!==void 0&&s.total_score!==null?me.value=s:qe.value=s&&s.detail||"评分失败"}catch(a){console.error("[score] 评分失败",a),qe.value="评分失败: "+a.message}finally{we.value=!1}}const se=60,K=44;function Oe(a,n,s){const u=(-90+360/Math.max(n,1)*a)*Math.PI/180,v=K*Math.max(0,Math.min(1,s));return[(se+v*Math.cos(u)).toFixed(1),(se+v*Math.sin(u)).toFixed(1)]}function Be(){const a=$.value||[],n=a.length||1;return a.map(function(s,u){const v=Oe(u,n,1),k=Oe(u,n,1.18);return{key:s,label:m(s),x:v[0],y:v[1],lx:k[0],ly:k[1]}})}function Ue(){const a=me.value;if(!a||!a.dimensions)return"";const n=$.value||[],s=n.length||1;return n.map(function(u,v){const k=a.dimensions[u]||{},Ge=k.score===null||k.score===void 0?0:Number(k.score);return Oe(v,s,Ge/100).join(",")}).join(" ")}function je(){const a=me.value;return!a||!a.dimensions?[]:($.value||[]).map(function(n){const s=a.dimensions[n]||{};return{key:n,label:m(n),score:s.score,weight:s.weight,weighted:s.weighted_score,status:s.status||"ok"}})}function $e(){const a=me.value;if(!a){ElementPlus.ElMessage.warning("请先计算评分");return}const n=["维度,分数,权重,加权分"];if(je().forEach(function(k){n.push([k.label,k.score===null||k.score===void 0?"unknown":k.score,k.weight==null?"":k.weight,k.weighted===null||k.weighted===void 0?"":k.weighted].join(","))}),n.push(""),n.push(["总分",a.total_score,"等级",a.level].join(",")),n.push(["一票否决",a.veto_flag?"是":"否",a.veto_reason||"",""].join(",")),a.missing_dimensions&&a.missing_dimensions.length&&n.push(["缺失维度",a.missing_dimensions.join("|"),"",""].join(",")),a.top_n_suggestion){const k=Object.keys(a.top_n_suggestion);n.push(["TopN 建议",k.join("|"),"",""].join(","))}const s=new Blob(["\uFEFF"+n.join(`
`)],{type:"text/csv;charset=utf-8"}),u=URL.createObjectURL(s),v=document.createElement("a");v.href=u,v.download="score-"+(String(de.value||"").trim()||"stock")+".csv",v.click(),URL.revokeObjectURL(u)}function Ce(){const a=P&&P.value&&P.value.factor_specs||null,n=(a&&a.length?a:O).slice();return n.some(function(s){return s.name==="composite_score"})||n.push({name:"composite_score",category:"score",label:"综合评分"}),n}window.Vue&&typeof window.Vue.watch=="function"&&D&&window.Vue.watch(D,function(){const a=Ce().map(function(n){return n.name});a.length&&a.indexOf(N.value)<0&&(N.value=a[0])});function Ke(){const a=Ce(),n=[],s={};return a.forEach(function(u){const v=u.category||"other";v in s||(s[v]={category:v,label:S[v]||v,items:[]},n.push(s[v])),s[v].items.push(u)}),n}return{factorKey:N,factorIcLoading:G,factorLayerLoading:j,factorIcReport:le,factorLayerResult:Y,factorOptions:O,runFactorIc:xe,runFactorLayer:Te,factorDetail:ae,factorDetailLoading:ue,runFactorDetail:Re,sweepGrid:ee,sweepResult:te,sweepMessage:U,sweepLoading:ce,sweepStability:oe,runSweep:L,factorRange:J,factorIcDegraded:ie,factorLayerDegraded:X,factorDetailDegraded:B,sweepDegraded:p,factorGroupedOptions:Ke,applySweepTemplate:f,renderFactorIcChart:A,renderFactorLayerChart:ye,scoreCode:de,scoreDims:ge,scoreConfigDims:$,scoreWeights:Se,scoreVeto:De,scoreVetoReason:be,scoreAutoLoading:l,scoreAutoMsg:i,prefillFromRun:d,autoEstimateDims:y,scoreLoading:we,scoreError:qe,scoreResult:me,scoreTopN:Pe,scoreDimLabel:m,scoreDimRows:je,scoreRadarAxes:Be,scoreRadarPolygon:Ue,loadScoreConfig:h,runScore:w,exportScore:$e,factorSelectOptions:Ce}}}})();(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.researchPage=window.__quantModules.researchPage||{},window.__quantModules.researchPage.history={create:function(r){const{seqOf:o,state:b,workbenchTab:V}=r,g=Vue.ref([]),D=Vue.ref(!1),I=Vue.ref(!1),P=Vue.ref(""),E=Vue.ref([]),C=Vue.ref(""),z=Vue.ref([]),T=Vue.ref(!1),N=Vue.ref(!1),G=50,j=Vue.ref(1),le=Vue.computed(function(){const l=g.value||[],i=(j.value-1)*G;return l.slice(i,i+G)}),Y=Vue.computed(function(){return Math.max(1,Math.ceil((g.value||[]).length/G))});function J(l){const i=Y.value;j.value=Math.min(Math.max(1,Number(l)||1),i);const d=document.querySelector(".main-content");d&&(d.scrollTop=0)}const ie=Vue.ref([]),X=Vue.ref(!1),B={factor_ic:"因子IC",layer:"分层",sweep:"扫描",backtest:"回测",stability:"稳定性",timing_matrix:"择时矩阵",timing:"择时",market_state:"市场状态",score:"评分",pattern_strategy:"形态策略",pattern_match:"形态匹配"};function p(l){return B[l]||l||"—"}function O(l){if(!l)return"—";const i=l.subject_names||{},d=l.subject_codes||[];if(d.length){const y=d.slice(0,3).map(function(m){return m+(i[m]?" "+i[m]:" —")});return d.length>3&&y.push("等 "+d.length+" 只"),y.join("、")}return l.subject||"—"}function S(l){b&&b.navigateTo&&b.navigateTo("shortterm",l)}function M(){b.currentSubPage.value="research-history",f()}async function f(){const l=o("researchHistory"),i=++l.n;D.value=!0,I.value=!1;try{const d=window.__quantModules&&window.__quantModules.core||{},y=typeof d.authHeaders=="function"?d.authHeaders():{},m=P.value?"?type="+encodeURIComponent(P.value):"",h=await fetch("/api/strategies/research-history"+m,{headers:y}).then(function(w){return w.json()});if(i!==l.n)return;g.value=h&&h.items||[],j.value=1}catch(d){console.error("[research-history] 加载失败:",d),I.value=!0}finally{D.value=!1}}async function q(){const l=o("researchExport"),i=++l.n;N.value=!0;try{const d=window.__quantModules&&window.__quantModules.core||{},y=typeof d.authHeaders=="function"?d.authHeaders():{},m=P.value?"?type="+encodeURIComponent(P.value):"",h=await fetch("/api/strategies/research-history/export"+m,{headers:y});if(!h.ok)throw new Error("HTTP "+h.status);const w=await h.blob();if(i!==l.n)return;const se=URL.createObjectURL(w),K=document.createElement("a");K.href=se,K.download="research_history.csv",document.body.appendChild(K),K.click(),document.body.removeChild(K),URL.revokeObjectURL(se)}catch(d){console.error("[research-history] 导出失败:",d)}finally{N.value=!1}}function W(l){const i=E.value.indexOf(l);i>=0?E.value.splice(i,1):E.value.length<10&&E.value.push(l)}function Z(l){C.value=C.value===l?"":l}async function ne(){const l=o("researchCompare"),i=++l.n,d=E.value;if(!(d.length<2)){T.value=!0;try{const y=window.__quantModules&&window.__quantModules.core||{},m=typeof y.authHeaders=="function"?y.authHeaders():{},h=await fetch("/api/strategies/research-history/compare",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},m),body:JSON.stringify({ids:d})}).then(function(w){return w.json()});if(i!==l.n)return;z.value=h&&h.items||[]}catch(y){console.error("[research-history] 对比失败:",y)}finally{T.value=!1}}}async function _e(l){try{await window.ElementPlus.ElMessageBox.confirm("确定删除该条实验记录？删除后不可恢复。","确认删除",{type:"warning"})}catch{return}try{const i=window.__quantModules&&window.__quantModules.core||{},d=typeof i.authHeaders=="function"?i.authHeaders():{},y=await fetch("/api/strategies/research-history/"+l,{method:"DELETE",headers:d}).then(function(m){return m.json()});if(y&&y.deleted){g.value=g.value.filter(function(h){return h.id!==l});const m=E.value.indexOf(l);m>=0&&E.value.splice(m,1)}}catch(i){console.error("[research-history] 删除失败:",i)}}const H=Vue.ref([]),F=Vue.ref(!1),Q=Vue.ref(!1),A=Vue.ref([]),ye=Vue.ref(!1);function ee(){const l=window.__quantModules&&window.__quantModules.core||{};return typeof l.authHeaders=="function"?l.authHeaders():{}}async function te(l){const i=l||b&&b.activeStrategyId&&b.activeStrategyId.value||"";if(!i){H.value=[],A.value=[];return}const d=o("smBtRecords"),y=++d.n;F.value=!0,Q.value=!1;try{const m=await fetch("/api/backtest/history?days=0&limit=100&sid="+encodeURIComponent(i),{headers:ee()}).then(function(w){return w.json()});if(y!==d.n)return;H.value=m&&m.data||[];const h=H.value.filter(function(w){return w.id&&!w.legacy}).map(function(w){return w.id});A.value=A.value.filter(function(w){return h.indexOf(w)>=0})}catch(m){if(y!==d.n)return;console.error("[strategy-manage] 回测记录加载失败:",m),Q.value=!0}finally{F.value=!1}}function U(l){if(!l)return;const i=A.value.indexOf(l);i>=0?A.value.splice(i,1):A.value.push(l)}function ce(l){A.value=l?H.value.filter(function(i){return i.id&&!i.legacy}).map(function(i){return i.id}):[]}async function oe(l){const i=window.ElementPlus||{};if(!i.ElMessageBox)return!1;try{return await i.ElMessageBox.confirm(l,"确认删除",{type:"warning"}),!0}catch{return!1}}function L(l){const i=window.ElementPlus||{};i.ElMessage&&i.ElMessage.error&&i.ElMessage.error(l)}async function xe(l){if(!(!l||!l.id||l.legacy)&&await oe("确定删除该条回测结果？删除后不可恢复。"))try{const i=await fetch("/api/strategies/research-history/"+encodeURIComponent(l.id),{method:"DELETE",headers:ee()}).then(function(d){return d.json()});if(!i||!i.deleted)throw new Error(i&&i.detail||"删除失败");await te(),await f()}catch(i){console.error("[strategy-manage] 删除回测记录失败:",i),L("删除失败: "+i.message)}}async function Te(){const l=(A.value||[]).slice(0,50);if(l.length&&await oe("确定删除选中的 "+l.length+" 条回测结果？删除后不可恢复。"))try{if(!await fetch("/api/strategies/research-history/batch-delete",{method:"POST",headers:Object.assign({"Content-Type":"application/json"},ee()),body:JSON.stringify({ids:l})}).then(function(d){return d.json()}))throw new Error("删除失败");A.value=[],ye.value=!1,await te(),await f()}catch(i){console.error("[strategy-manage] 批量删除回测记录失败:",i),L("批量删除失败: "+i.message)}}async function ae(){X.value=!0;try{const l=window.__quantModules&&window.__quantModules.core||{},i=typeof l.authHeaders=="function"?l.authHeaders():{},d=await fetch("/api/strategies/research-history?limit=200",{headers:i}).then(function(h){return h.json()}),y=d&&d.items||[],m={};y.forEach(function(h){if(h.type!=="backtest")return;const w=h.subject||"";(!m[w]||String(h.created_at)>String(m[w].created_at))&&(m[w]=h)}),ie.value=Object.keys(m).map(function(h){const w=m[h].summary||{};return{sid:h,ts:m[h].created_at,annual_return:w.annual_return,max_drawdown:w.max_drawdown,sharpe_ratio:w.sharpe_ratio,win_rate:w.win_rate}})}catch(l){console.error("[overview-compare] 加载失败:",l)}finally{X.value=!1}}const ue=Vue.ref([]),Re=Vue.ref(!1),ke=Vue.ref(""),$=Vue.ref(!1),Se=Vue.ref(""),de=Vue.ref("recent"),ge=Vue.ref(!1);async function De(l){if(!(ue.value.length&&!l)){Re.value=!0,ke.value="";try{const i=window.__quantModules&&window.__quantModules.core||{},d=typeof i.authHeaders=="function"?i.authHeaders():{},y=await fetch("/api/strategies/overview",{headers:d});if(!y.ok)throw new Error("HTTP "+y.status);const m=await y.json();ue.value=m&&m.items||[],$.value=!!(m&&m.degraded)}catch(i){ke.value=String(i&&i.message?i.message:i)}finally{Re.value=!1}}}function be(l){const i=Number(l);return isFinite(i)?i:null}const we=Vue.computed(function(){var l=(Se.value||"").trim().toLowerCase(),i=ue.value.filter(function(y){return ge.value&&!y.enabled?!1:l?(String(y.name)+" "+String(y.id)+" "+String(y.id_cn)).toLowerCase().indexOf(l)>=0:!0}),d=de.value;return i=i.slice().sort(function(y,m){if(d==="return"){var h=be(y.last_backtest&&y.last_backtest.annual_return),w=be(m.last_backtest&&m.last_backtest.annual_return);return h===null&&w===null?0:h===null?1:w===null?-1:w-h}if(d==="holdings")return(be(m.holdings_count)||0)-(be(y.holdings_count)||0);var se=y.last_run&&y.last_run.started_at||"",K=m.last_run&&m.last_run.started_at||"";return!se&&!K?0:se?K&&String(K)>String(se)?1:-1:1}),i});function qe(l){if(!l)return"—";var i=l.last_run&&l.last_run.status;return i==="running"?"运行中":i==="failed"?"上次失败":l.enabled?"正常":"未纳管"}function me(l){l&&(b.activeStrategyId&&(b.activeStrategyId.value=l),V&&(V.value="manage"),b.currentSubPage.value="strategy-workbench")}function Pe(l){l&&(V&&(V.value="backtest"),b.currentSubPage.value="strategy-workbench",b.activeStrategyId&&(b.activeStrategyId.value=l),b.backtestStrategy&&(b.backtestStrategy.value=l),b.backtestSelected&&(b.backtestSelected.value=[l]),b.setBacktestMonths&&b.setBacktestMonths(18))}return{researchHistory:g,researchHistoryLoading:D,researchHistoryError:I,researchHistoryType:P,researchHistorySelected:E,researchDetailId:C,researchCompareRows:z,researchCompareLoading:T,researchExportLoading:N,researchTypeLabel:p,researchSubjectLabel:O,goShortterm:S,openResearchHistory:M,researchHistoryPage:j,researchHistoryPaged:le,researchHistoryPageCount:Y,setResearchHistoryPage:J,loadResearchHistory:f,exportResearchHistory:q,toggleResearchSelect:W,toggleResearchDetail:Z,runResearchCompare:ne,deleteResearchHistory:_e,smBtRows:H,smBtLoading:F,smBtError:Q,smBtSelected:A,smBtAllSelected:ye,loadSmBtRecords:te,toggleSmBtSelect:U,toggleSmBtSelectAll:ce,deleteSmBtRecord:xe,batchDeleteSmBtRecords:Te,overviewCompareRows:ie,overviewCompareLoading:X,loadOverviewCompare:ae,goBacktestFor:Pe,strategyOverview:ue,strategyOverviewLoading:Re,strategyOverviewError:ke,strategyOverviewDegraded:$,overviewKeyword:Se,overviewSortKey:de,overviewOnlyEnabled:ge,strategyCardRows:we,loadStrategyOverview:De,strategyStatusText:qe,openStrategyManageFor:me}}}})();(function(){window.__quantComponents=window.__quantComponents||{},window.__quantComponents.StrategyBoard={name:"qc-strategy-board",props:{rows:{type:Array,default:()=>[]},loading:{type:Boolean,default:!1},error:{type:String,default:""},keyword:{type:String,default:""},sortKey:{type:String,default:"recent"},onlyEnabled:{type:Boolean,default:!1},degraded:{type:Boolean,default:!1},selectable:{type:Boolean,default:!1},selected:{type:Array,default:()=>[]}},emits:["update:keyword","update:sortKey","update:onlyEnabled","update:selected","backtest","detail","retry"],computed:{summaryText(){const r=this.rows.length,o=this.rows.filter(g=>g.last_backtest).length,b=(this.selected||[]).length,V=`共 ${r} 个策略 · 已有回测记录 ${o} 个 · 点「回测」直接带入默认 18 个月/100 万`;return this.selectable?`${V} · 已勾选 ${b} 个（可全选后一键批量回测）`:V},allSelected(){return this.rows.length>0&&this.rows.every(r=>(this.selected||[]).indexOf(r.id)>=0)}},methods:{toggleOne(r){const o=(this.selected||[]).slice(),b=o.indexOf(r);b>=0?o.splice(b,1):o.push(r),this.$emit("update:selected",o)},toggleAll(r){this.$emit("update:selected",r?this.rows.map(o=>o.id):[])},fmtPct(r){const o=Number(r);return r==null||!isFinite(o)?"—":o.toFixed(2)+"%"},fmtNum(r){const o=Number(r);return r==null||!isFinite(o)?"—":o.toFixed(2)},statusClass(r){const o=r&&r.last_run&&r.last_run.status;return o==="running"?"is-running":o==="failed"?"is-failed":r&&!r.enabled?"is-idle":"is-ok"},statusText(r){const o=r&&r.last_run&&r.last_run.status;return o==="running"?"运行中":o==="failed"?"上次失败":r&&!r.enabled?"未纳管":"正常"},lastRunText(r){const o=r&&r.last_run&&(r.last_run.finished_at||r.last_run.started_at);return o?String(o).replace("T"," ").slice(0,16):"从未运行"},pnlClass(r){if(r==null||r==="")return"";const o=Number(r);return isFinite(o)?o>=0?"is-rise":"is-fall":""}},template:`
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
                <div key="research" class="qc-density-compact">
                    <!-- V6.9.4 (FIX): 根 v-if currentPage 判断在组件内为死值导致整页空白 — 移除, 子页由 currentSubPage 控制 -->
                    <!-- V6.9.3 (F11.2): 策略研究菜单恒显 — 移除 researchMenuEnabled 占位分支 -->
                    <!-- V4.9 (P2): 研究概览子页 · v7.31 (B2): 页面级容器走 PageShell 契约 -->
                    <qc-page-shell v-if="currentSubPage === 'research-overview'" title="策略研究" subtitle="资产总览 · 策略注册表 · 微调/自定义 · 最近回测横向对比" density="compact">
                        <!-- v7.36 (R3 / PAG-07): 本周研究重点一句话 -->
                        <div class="research-weekly-focus">{{ researchWeeklyFocus }}</div>
                        <!-- 6.3.1 (T-6.3.1.3): 四态统一 — 加载/错误/空态收敛到 qc-state-panel -->
                        <!-- v7.54: 可见标题统一单一来源；具体业务语义与超时差异由 aria-label / 诊断条承载 -->
                        <div v-if="strategiesErrorDetail" class="text-danger-semibold mt-8" role="alert">{{ strategiesErrorDetail }}</div>
                        <qc-state-panel v-if="strategiesLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="strategiesError" type="error" :title="t('common.errorTitle')" :aria-label="t('state.strategiesError')" :desc="t('state.descService')" @retry="loadStrategies"></qc-state-panel>
                        <qc-state-panel v-else-if="strategies.length === 0 && variants.length === 0 && customs.length === 0" type="empty" icon="flask-conical" :title="t('state.emptyStrategyResearch')" :desc="t('state.descEmptyStrategyResearch')" action-text="去策略管理" action-key="go_strategy"></qc-state-panel>
                        <template v-else>
                        <!-- v7.29 (DS2 M3): 快速入口走 StatCard 契约 (图标 + 数值 + 标签) -->
                        <div class="dashboard-grid">
                            <qc-stat-card class="clickable" icon="flask-conical" :value="strategies.length" label="策略总数" @click="currentSubPage = 'quant-research'"></qc-stat-card>
                            <qc-stat-card class="clickable" icon="pencil" :value="variants.length" label="微调策略" @click="openStrategyManage('template')"></qc-stat-card>
                            <qc-stat-card class="clickable" icon="rocket" :value="customs.length" label="自定义策略" @click="openStrategyManage('custom')"></qc-stat-card>
                            <qc-stat-card class="clickable" icon="file-text" :value="marketReviews.length" label="市场复盘" @click="goShortterm('market-review')"></qc-stat-card>
                            <!-- 5.1.0 (T-5.1.4): 研究历史入口 (实验持久化) -->
                            <qc-stat-card class="clickable" icon="folder" :value="researchHistory.length" label="研究记录" @click="openResearchHistory"></qc-stat-card>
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
                                            <td :class="r.annual_return == null ? 'text-tertiary' : (r.annual_return >= 0 ? 'is-rise' : 'is-fall')">{{ fmtPct(r.annual_return) }}</td>
                                            <!-- v7.22: 回撤统一按负向指标展示，避免两条后端路径符号口径相反导致一红一绿 -->
                                            <td class="is-fall">{{ fmtPct(-Math.abs(r.max_drawdown || 0)) }}</td>
                                            <td>{{ fmtNum(r.sharpe_ratio) }}</td>
                                            <!-- v7.22: 胜率无正号；时间单行显示 -->
                                            <td>{{ fmtPct(r.win_rate).replace('+', '') }}</td>
                                            <td class="text-sm-tertiary qr-ts">{{ emptyText(r.ts ? r.ts.slice(0, 16).replace('T', ' ') : '') }}</td>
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
                                <div class="consensus-code"><qc-icon name="flask-conical" :size="14" /> 量化研究
                                    <span class="quick-entry-badge">推荐</span>
                                    <span v-if="isRecentEntry('quant-research')" class="quick-entry-badge is-recent">最近使用</span>
                                </div>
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
                    </qc-page-shell>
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
                        <div v-if="strategiesErrorDetail" class="text-danger-semibold mt-8" role="alert">{{ strategiesErrorDetail }}</div>
                        <!-- v3.19 (策略研究 P0): 策略注册表 → schema 表单 → 运行/回测/PTrade 导出 -->
                        <qc-state-panel v-if="strategiesLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="strategiesError" type="error" :title="t('common.errorTitle')" :aria-label="t('state.strategiesManageError')"
                            :desc="t('state.descService')" @retry="loadStrategies"></qc-state-panel>
                        <qc-state-panel v-else-if="strategies.length === 0" type="empty" icon="flask-conical" :title="t('state.emptyStrategy')" :desc="t('state.descEmptyStrategy')" action-text="去创建策略" action-key="go_strategy"></qc-state-panel>
                        <template v-else>
                            <div id="qr-run" class="flex-wrap mb-4">
                                <qc-stat-card icon="flask-conical" :value="strategies.length" label="策略总数"></qc-stat-card>
                                <qc-stat-card :value="activeStrategy ? activeStrategy.name : '—'" label="当前策略"><template #meta><span class="qc-status-dot is-success"></span></template></qc-stat-card>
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
                                            <span v-for="sym in run.summary.symbols" :key="sym" class="qc-badge"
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
                            <!-- v7.31 (B2): 因子研究参数区走 FilterBar 契约 -->
                            <qc-filter-bar :fields="[{ key: 'factor', label: '因子' }, { key: 'range', label: '研究窗口' }]"
                                           class="mb-12">
                                <template #factor>
                                    <el-select class="w-select-lg" v-model="factorKey" size="small" placeholder="选择因子">
                                        <el-option-group v-for="g in factorGroupedOptions()" :key="g.category" :label="g.label">
                                            <el-option v-for="f in g.items" :key="f.name" :label="LX.factorWithCategory(f.name, f.category, f.label, f.category_cn)" :value="f.name" />
                                        </el-option-group>
                                    </el-select>
                                </template>
                                <template #range>
                                    <!-- v7.14 (FR-2): 研究时间窗口 -->
                                    <el-date-picker class="w-260" v-model="factorRange" type="daterange" size="small" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" value-format="YYYY-MM-DD"/>
                                </template>
                                <template #actions>
                                    <el-button size="small" type="primary" @click="runFactorIc" :loading="factorIcLoading">IC 分析</el-button>
                                    <el-button size="small" @click="runFactorLayer" :loading="factorLayerLoading">分层回测</el-button>
                                    <el-button size="small" @click="runFactorDetail" :loading="factorDetailLoading">因子详情</el-button>
                                </template>
                            </qc-filter-bar>
                            <!-- v7.14 (FR-3): 数据降级持久警示条 -->
                            <div v-if="factorIcDegraded || factorLayerDegraded || factorDetailDegraded" class="qr-degraded-banner" role="alert">
                                <qc-icon name="alert-triangle" :size="14" /> 数据源不可达，以下结果基于模拟数据，不可作为研究结论
                            </div>
                            <!-- IC 报告 -->
                            <div v-if="factorIcReport" class="factor-ic-report">
                                <div class="grid-auto-fit-140-mb16">
                                    <!-- v7.31 (B3/A 线): IC 口径按专业展示 —— IC 均值 4 位小数（与后端精度一致，
                                         2 位会把 0.0412 显示成 0.04 丢失有效信息）；胜率换算成百分比，
                                         0.48 与 48% 的读法差别很大，不能只给小数。 -->
                                    <qc-stat-card :value="fmtNum(factorIcReport.ic_mean, 4)" label="IC 均值" icon="bar-chart-3"></qc-stat-card>
                                    <qc-stat-card :value="fmtNum(factorIcReport.icir, 2)" label="ICIR" icon="activity"></qc-stat-card>
                                    <!-- 胜率不用 fmtPct：本项目存在多个同名格式化实现（一个带 + 号且固定 2 位），
                                         这里显式算百分比，保证「0~1 小数 → 整数百分比」口径唯一。 -->
                                    <qc-stat-card :value="factorIcReport.win_rate == null ? '—' : ((factorIcReport.win_rate * 100).toFixed(0) + '%')" label="IC>0 胜率" icon="target"></qc-stat-card>
                                    <qc-stat-card :value="factorIcReport.grade" label="评级" icon="badge-check"></qc-stat-card>
                                </div>
                                <!-- v7.14 (FR-4): IC 时序曲线 · v7.31 (B2): 走 ChartCard 契约统一图表头/单位/备注 -->
                                <qc-chart-card class="mt-8" title="IC 时序" unit="Rank IC" aspect="auto" :note="'样本 ' + (factorIcReport.count || 0) + ' 日'">
                                    <div class="w-100-h240" id="factorIcChart"></div>
                                </qc-chart-card>
                            </div>
                            <!-- 分层回测 -->
                            <div v-if="factorLayerResult" class="factor-layer-result">
                                <div class="flex-wrap-gap-12-mb16-c">
                                    <qc-stat-card v-for="ly in factorLayerResult.layers" :key="ly.layer"><div class="stat-value text-lg" :class="ly.layer === factorLayerResult.layers.length ? 'up' : (ly.return < 0 ? 'down' : 'flat')">{{ fmtPct(ly.return) }}</div>
<div class="stat-label">层 {{ ly.layer }}</div></qc-stat-card>
                                </div>
                                <div class="text-sm-tertiary-mt8" :class="factorLayerResult.monotonic ? 'up' : 'down'">
                                    单调性: {{ factorLayerResult.monotonic ? '单调递增 ✓' : '非单调' }} · 多空价差 {{ fmtPct(factorLayerResult.spread) }}
                                </div>
                                <!-- v7.14 (FR-4): 分层收益柱状图(涨红跌绿) · v7.31 (B2): ChartCard 契约 -->
                                <qc-chart-card class="mt-8" title="分层累计收益" unit="%" aspect="auto" :note="'多空价差 ' + fmtPct(factorLayerResult.spread)">
                                    <div class="w-100-h240" id="factorLayerChart"></div>
                                </qc-chart-card>
                            </div>
                            <!-- T-5.1.16: 因子详情面板 (定义/覆盖度/IC衰减/换手/多重检验/近2年) -->
                            <div v-if="factorDetail" class="factor-detail-panel mt-8">
                                <div class="card-title"><qc-icon name="file-text" :size="16" /> 因子详情 <span class="text-sm-tertiary">{{ factorDetail.meta.name }} · {{ factorDetail.meta.category }}</span></div>
                                <div v-if="factorDetail.meta.description" class="text-sm-tertiary-mt8">{{ factorDetail.meta.description }}</div>
                                <!-- 覆盖度 -->
                                <div class="grid-auto-fit-140-mb16 mt-8">
                                    <!-- v7.31 (FR-B3): 因子二级指标统一 compact，让 IC/ICIR/胜率/评级保持一级视觉重量 -->
                                    <qc-stat-card size="compact" :value="fmtPct(factorDetail.coverage * 100, 0)" label="因子覆盖度"></qc-stat-card>
                                    <qc-stat-card size="compact" :value="factorDetail.ic_decay.optimal_window || '—'" label="最优持有期"></qc-stat-card>
                                    <qc-stat-card size="compact" :value="fmtNum(factorDetail.turnover.annual_turnover, 0)" label="年化换手"></qc-stat-card>
                                    <qc-stat-card size="compact" :value="fmtPct(factorDetail.turnover.cost_drag_pct, 1)" label="年化成本拖累"></qc-stat-card>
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
                                    <qc-stat-card v-for="k in scoreConfigDims" :key="'sd-' + k"><div class="stat-label">{{ scoreDimLabel(k) }}<span v-if="scoreWeights && scoreWeights[k] != null" class="text-sm-tertiary"> · {{ fmtPct(scoreWeights[k] * 100, 0) }}</span></div>
                                        <el-input size="small" v-model="scoreDims[k]" placeholder="0-100" /></qc-stat-card>
                                </div>
                                <div class="flex-wrap-gap-12-mb16-c">
                                    <el-checkbox v-model="scoreVeto">一票否决</el-checkbox>
                                    <el-input class="w-260" size="small" v-model="scoreVetoReason" placeholder="否决理由(可选)" :disabled="!scoreVeto" />
                                    <span class="text-sm-tertiary">TopN 建议</span>
                                    <el-input-number class="w-140" size="small" v-model="scoreTopN" :min="1" :max="50" :step="1" controls-position="right" />
                                </div>
                                <!-- 统一四态: 加载 / 错误 / 空 / 结果 -->
                                <qc-state-panel v-if="scoreLoading" type="loading"></qc-state-panel>
                                <qc-state-panel v-else-if="scoreError" type="error" :title="scoreError" @retry="runScore"></qc-state-panel>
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
                                            <qc-stat-card><div class="stat-value text-lg" :class="scoreResult.veto_flag ? 'down' : (scoreResult.total_score >= 60 ? 'up' : '')">{{ scoreResult.total_score }}</div>
                                                
                                                <!-- v7.16 FR-8: 缺维度覆盖率标注 -->
                                                <div v-if="scoreResult.coverage_note" class="qc-note" style="font-size:var(--qc-font-size-xs);color:var(--color-warning)">{{ scoreResult.coverage_note }}</div>
                                                <div class="qc-note qc-disclaimer" style="font-size:var(--qc-font-size-xs);opacity:.8">{{ t('common.disclaimer') }}</div>
<div class="stat-label">综合评分 · {{ scoreResult.level }}</div></qc-stat-card>
                                            <div class="flex-wrap-gap-12-mb16-c">
                                                <span class="qc-badge" :class="scoreResult.veto_flag ? 'is-warn' : 'is-up'">
                                                    {{ scoreResult.veto_flag ? '一票否决: ' + (scoreResult.veto_reason || '已触发') : '未触发否决' }}
                                                </span>
                                                <span v-if="scoreResult.missing_dimensions && scoreResult.missing_dimensions.length" class="qc-badge is-warn">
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
                                                TopN 建议: <span v-for="(w, sym) in scoreResult.top_n_suggestion" :key="'tn-' + sym" class="qc-badge">{{ sym }} {{ fmtPct(w * 100, 0) }}</span>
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
                        <!-- v7.37 (R4 / R4-10): 页面说明, 避免内容只占半屏 -->
                        <div class="qc-page-note">
                            <div class="qc-page-note-title"><qc-icon name="info" :size="14" /> 使用说明</div>
                            <ul class="qc-page-note-list">
                                <li>「策略运行」按纳管配置生成持仓；手工运行不影响定时任务，导出 PTrade 代码前需先选择策略。</li>
                                <li>「因子研究 / 个股评分 / 参数扫描」结果会写入研究记录，可在「研究记录」页回看与对比。</li>
                                <li>参数方案与复制副本只影响当前策略，不修改母本策略的默认参数与历史结果。</li>
                            </ul>
                        </div>
                    </div>
                    <div v-else-if="currentSubPage === 'strategy-workbench' && workbenchTab === 'manage'" class="card">
                        <!-- v7.28.2: 策略工作台 = 策略管理(模板编辑/全新创建) + 策略回测, 页内双页签 -->
                        <!-- v7.37 (R4 / R4-20): 区块标题改为「策略管理」, 与面包屑/列表标题不再同名 -->
                        <qc-page-head icon="layers" title="策略管理" desc="管理：模板编辑/全新创建 · 回测：选策略跑净值曲线"></qc-page-head>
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
                        <div v-if="activeStrategyId && strategyManageMode === 'template'" class="qc-mt12">
                            <el-collapse class="qr-lock-collapse">
                                <el-collapse-item name="lock" title="参数锁定与追踪 (审计/校验一致)">
                                    <qc-param-lock :sid="activeStrategyId || ''" :params="paramValues"></qc-param-lock>
                                </el-collapse-item>
                            </el-collapse>
                        </div>
                        <!-- 6.3.1 (T-6.3.1.3): 四态统一 — 策略管理加载/错误/空态 -->
                        <div v-if="strategiesErrorDetail" class="text-danger-semibold mt-8" role="alert">{{ strategiesErrorDetail }}</div>
                        <qc-state-panel v-if="strategiesLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="strategiesError" type="error" :title="t('common.errorTitle')" :desc="t('state.descService')" @retry="loadStrategies"></qc-state-panel>
                        <qc-state-panel v-else-if="strategies.length === 0 && variants.length === 0 && customs.length === 0" type="empty" icon="layers" :title="t('state.emptyStrategyManage')" :desc="t('state.descEmptyStrategyManage')" action-text="去创建策略" action-key="go_strategy"></qc-state-panel>
                        <template v-if="strategyManageMode === 'template'">
                        <!-- v3.22 (I3A): 第1步 选择母本 + 复制 -->
                        <!-- v7.37 (R4 / R4-20): 行内表单左对齐, 不再被 column flex 居中 -->
                        <div class="flex-wrap-gap-12-mb16-c qr-mother-form">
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
                    <!-- v7.31 (B2): 策略工作台页面级容器走 PageShell 契约 -->
                    <qc-page-shell v-else-if="currentSubPage === 'strategy-workbench' && workbenchTab === 'backtest'"
                                   title="策略工作台" subtitle="管理：模板编辑 / 全新创建 · 回测：选策略跑净值曲线" density="compact">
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
                        <!-- v7.31 (B2): 回测参数走 FilterBar 契约 — 标签/字段/动作区对齐全站 -->
                        <qc-filter-bar :fields="[{ key: 'strategy', label: '策略' }, { key: 'range', label: '回测区间' }, { key: 'capital', label: '初始资金（元）' }]">
                            <template #strategy>
                                <el-select class="w-select-md" v-model="backtestStrategy" size="small" placeholder="单选策略" :loading="!backtestStrategies.length" @change="pickBacktestStrategy">
                                    <el-option v-for="s in backtestStrategies" :key="s.id" :label="s.name + ' (' + s.id + ')'" :value="s.id" />
                                </el-select>
                            </template>
                            <template #range>
                                <div class="qc-filter-inline">
                                    <el-date-picker class="w-260" v-model="backtestRange" type="daterange" size="small" range-separator="至" start-placeholder="开始日期" end-placeholder="结束日期" value-format="YYYY-MM-DD"/>
                                    <!-- v7.19 (T3.1): 快捷档 — 默认 18 个月，一键切换常用窗口，避免每次手点日历 -->
                                    <div class="qc-bt-quick" role="group" aria-label="回测区间快捷档">
                                        <el-button v-for="m in [6, 12, 18, 36]" :key="m" size="small"
                                                   :type="backtestMonths === m ? 'primary' : 'default'"
                                                   :plain="backtestMonths !== m" @click="setBacktestMonths(m)">{{ m }}个月</el-button>
                                    </div>
                                </div>
                            </template>
                            <template #capital>
                                <el-input-number class="w-140" v-model="backtestCapital" size="small" :min="10000" :step="100000"/>
                            </template>
                            <template #actions>
                                <el-button type="primary" size="small" @click="runBacktest" :loading="backtestRunning" :disabled="backtestRunning || (!backtestSelected.length && !backtestStrategy)">
                                    <qc-icon name="play" :size="14" /> {{ backtestSelected.length > 1 ? ('批量回测 (' + backtestSelected.length + ')') : '运行回测' }}
                                </el-button>
                                <el-button v-if="backtestRunning" size="small" @click="cancelBacktest">取消</el-button>
                            </template>
                        </qc-filter-bar>
                        <!-- v7.29: 任务进度 —— 重计算在独立子进程运行, 页面可继续操作 · v7.31 (B2): TaskProgress 契约 -->
                        <qc-task-progress v-if="backtestRunning" class="mb-12"
                                          label="回测计算中" :detail="backtestMessage || '独立子进程运行，可继续操作页面'"
                                          :percent="backtestProgress" status="running"
                                          @cancel="cancelBacktest"></qc-task-progress>
                        <!-- v7.19 (T3.1): 参数回显 — 让用户核对「我选的区间/资金」是否真被采用 -->
                        <div class="text-sm-tertiary-mt8" v-if="backtestResult && backtestResult.used_range">
                            本次回测口径：区间 {{ backtestResult.used_range }} · 初始资金
                            {{ backtestResult.initial_capital != null ? fmtNum(backtestResult.initial_capital) : '—' }} 元
                            <!-- v7.32 FR-1: 费用逐项来自后端 cost_profile，不再前端硬编码（原写死"费率0.03%/滑点0.1%"，与模型实际值不符） -->
                            <template v-if="backtestResult.cost_profile">
                                · 档位 {{ backtestResult.cost_profile.name }}
                                · 佣金 {{ fmtPct(backtestResult.cost_profile.commission_rate * 100, 3) }}
                                · 印花 {{ fmtPct(backtestResult.cost_profile.stamp_duty_rate * 100, 3) }}（仅卖）
                                · 过户 {{ fmtPct(backtestResult.cost_profile.transfer_fee_rate * 100, 4) }}
                                · 滑点 {{ fmtPct(backtestResult.cost_profile.slippage * 100, 3) }}
                                · 冲击 {{ fmtPct(backtestResult.cost_profile.impact * 100, 3) }}
                                · 往返成本 <b>{{ fmtPct(backtestResult.cost_profile.round_trip_rate * 100, 3) }}</b>
                            </template>
                            <span v-if="backtestResult.data_lag_days" class="qc-chip is-warning">
                                行情末端滞后 {{ backtestResult.data_lag_days }} 天
                            </span>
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
                            <!-- v7.31 (FR-B3): 一级指标（决策用）带图标 + 标准尺寸；二级指标（金额解释）走 compact，
                                 形成「先看收益率/风险，再看金额」的阅读顺序。 -->
                            <div class="grid-auto-fit-140-mb16">
                                <qc-stat-card :value="fmtPct(backtestResult.total_return_pct)" label="总收益率 ⓘ" icon="trending-up" tone="brand"><el-tooltip content="区间累计收益率 = (期末净值 / 期初净值 - 1) × 100%" placement="top"></el-tooltip></qc-stat-card>
                                <qc-stat-card icon="calendar"><div class="stat-value text-lg" :title="backtestResult.annual_return_reason || ''">{{ backtestResult.sample_insufficient ? '样本不足（<18个月）' : fmtPct(backtestResult.annual_return_pct) }}</div>
                                    <el-tooltip content="年化收益 = 区间收益折算为 1 年期复利收益; 样本不足 18 个月时不输出年化" placement="top"></el-tooltip>
<div class="stat-label">年化收益 ⓘ</div></qc-stat-card>
                                <qc-stat-card :value="fmtPct(backtestResult.max_drawdown_pct)" label="最大回撤 ⓘ" icon="activity" tone="warning"><el-tooltip content="最大回撤 = 净值从峰值到谷底的最大跌幅, 负值表示亏损幅度" placement="top"></el-tooltip></qc-stat-card>
                                <qc-stat-card :value="fmtNum(backtestResult.sharpe_ratio)" label="夏普比率 ⓘ" icon="target"><el-tooltip content="夏普比率 = 年化超额收益 / 年化波动率; >1 较好, >2 优秀; 样本内交易数不足时 profit_factor 与 Kelly 仓位建议会显示 0.0(非异常)" placement="top"></el-tooltip></qc-stat-card>
                            </div>
                            <!-- v7.19 (T3.1): 金额口径的两张卡 — 「赚了多少钱」比百分比更直观；v7.31: 降为二级 compact -->
                            <div class="grid-auto-fit-140-mb16" v-if="backtestResult.final_equity !== ''">
                                <qc-stat-card size="compact" :value="fmtNum(backtestResult.final_equity)" label="期末权益（元）"></qc-stat-card>
                                <qc-stat-card size="compact"><div class="stat-value" :class="Number(backtestResult.total_pnl) >= 0 ? 'qc-pnl-up' : 'qc-pnl-down'">{{ Number(backtestResult.total_pnl) >= 0 ? '+' : '' }}{{ fmtNum(backtestResult.total_pnl) }}</div>
<div class="stat-label">总盈亏（元）</div></qc-stat-card>
                            </div>
                            <!-- v7.31 (FR-C3): 可信度审计 — DSR 剔除多重检验 / PBO 检验选择偏差 / Bootstrap 区间。
                                 不通过时必须在标题处显著标注，不允许只展示好看的指标。 -->
                            <div class="card mt-14 qc-audit">
                                <div class="card-title">
                                    <qc-icon name="shield" :size="16" /> 可信度审计
                                    <span class="text-sm-tertiary">DSR 剔除多重检验 · PBO 检验选择偏差 · Bootstrap 置信区间</span>
                                    <span v-if="credibilityAudit && credibilityAudit.conclusion" class="qc-chip qc-audit__verdict"
                                          :class="{ 'is-success': credibilityAudit.conclusion.level === '可用',
                                                    'is-warning': credibilityAudit.conclusion.level === '观察',
                                                    'is-danger': credibilityAudit.conclusion.level === '不可用',
                                                    'is-info': credibilityAudit.conclusion.level === '不足以判定' }">
                                        {{ credibilityAudit.conclusion.level }}
                                    </span>
                                </div>
                                <!-- v7.31 (FR-C4): 结论句 —— 系统直接给「能不能用」，并附判据，不让人自己猜 -->
                                <div v-if="credibilityAudit && credibilityAudit.conclusion" class="qc-audit__headline"
                                     :class="{ 'is-success': credibilityAudit.conclusion.level === '可用',
                                               'is-warning': credibilityAudit.conclusion.level === '观察',
                                               'is-danger': credibilityAudit.conclusion.level === '不可用' }">
                                    {{ credibilityAudit.conclusion.headline }}
                                </div>
                                <qc-state-panel v-if="credibilityAuditLoading" type="loading" size="sm"></qc-state-panel>
                                <qc-state-panel v-else-if="credibilityAuditError" type="error" size="sm"
                                                :title="credibilityAuditError"></qc-state-panel>
                                <template v-else-if="credibilityAudit">
                                    <div class="grid-auto-fit-140-mb16">
                                        <qc-stat-card :value="fmtNum(credibilityAudit.dsr && credibilityAudit.dsr.dsr, 3)"
                                                      label="DSR（需 ≥ 0.95）"
                                                      :tone="credibilityAudit.dsr && credibilityAudit.dsr.pass ? 'success' : 'warning'"
                                                      :icon="credibilityAudit.dsr && credibilityAudit.dsr.pass ? 'check' : 'alert-triangle'"></qc-stat-card>
                                        <qc-stat-card :value="credibilityAudit.pbo && credibilityAudit.pbo.pbo != null ? fmtNum(credibilityAudit.pbo.pbo, 3) : '未测'"
                                                      label="PBO（需 ≤ 0.5）"
                                                      :tone="credibilityAudit.pbo && credibilityAudit.pbo.pbo != null ? (credibilityAudit.pbo.pass ? 'success' : 'warning') : ''"
                                                      icon="layers"></qc-stat-card>
                                        <qc-stat-card :value="fmtNum(credibilityAudit.dsr && credibilityAudit.dsr.sharpe, 2)"
                                                      label="年化 Sharpe"
                                                      icon="trending-up"></qc-stat-card>
                                        <qc-stat-card :value="fmtNum(credibilityAudit.dsr && credibilityAudit.dsr.sr0, 2)"
                                                      label="零假设门槛 SR₀"
                                                      icon="target"></qc-stat-card>
                                    </div>
                                    <div v-if="credibilityAudit.bootstrap && credibilityAudit.bootstrap.annual_return" class="grid-auto-fit-140-mb16">
                                        <qc-stat-card :value="fmtPct(credibilityAudit.bootstrap.annual_return[0] * 100) + ' ~ ' + fmtPct(credibilityAudit.bootstrap.annual_return[1] * 100)"
                                                      label="年化 95% 区间" icon="bar-chart-3"></qc-stat-card>
                                        <qc-stat-card :value="fmtPct(credibilityAudit.bootstrap.max_drawdown[0] * 100) + ' ~ ' + fmtPct(credibilityAudit.bootstrap.max_drawdown[1] * 100)"
                                                      label="最大回撤 95% 区间" icon="activity"></qc-stat-card>
                                    </div>
                                    <div class="text-sm-tertiary-mt8">
                                        {{ credibilityAudit.note }}
                                        <template v-if="credibilityAudit.dsr && credibilityAudit.dsr.reason"> · {{ credibilityAudit.dsr.reason }}</template>
                                        <template v-if="credibilityAudit.pbo && credibilityAudit.pbo.reason"> · {{ credibilityAudit.pbo.reason }}</template>
                                        <template v-if="credibilityAudit.bootstrap && credibilityAudit.bootstrap.reason"> · {{ credibilityAudit.bootstrap.reason }}</template>
                                    </div>
                                    <div class="text-xs-tertiary mt-4">
                                        样本 {{ credibilityAudit.n_obs }} 日 · 试验次数 {{ credibilityAudit.n_trials }}（本次回测的策略数）
                                    </div>
                                </template>
                            </div>
                            <!-- v7.29: 多策略分策略对比 + 等权组合汇总 -->
                            <!-- v7.31 (B2): 批量回测对比表走 DataTable 契约 -->
                            <qc-data-table v-if="backtestBatchRows.length > 1" class="mb-12" :rows="backtestBatchRows"
                                           title="分策略对比" max-height="260">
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
                            </qc-data-table>
                            <div v-if="backtestBatchRows.length > 1 && backtestPortfolio && backtestPortfolio.ok" class="grid-auto-fit-140-mb16">
                                <qc-stat-card :value="fmtPct(backtestPortfolio.metrics.total_return)" label="等权组合总收益"></qc-stat-card>
                                <qc-stat-card :value="backtestPortfolio.metrics.annual_return == null ? '样本不足' : fmtPct(backtestPortfolio.metrics.annual_return)" label="等权组合年化"></qc-stat-card>
                                <qc-stat-card :value="fmtPct(backtestPortfolio.metrics.max_drawdown)" label="等权组合最大回撤"></qc-stat-card>
                                <qc-stat-card :value="fmtNum(backtestPortfolio.metrics.sharpe_ratio)" label="等权组合夏普"></qc-stat-card>
                            </div>
                            <div class="w-100-h320" id="backtestEquityChart"></div>
                            <div class="text-sm-tertiary-mt8">
                                {{ backtestResult.message || '' }}
                            </div>
                        </template>
                        <qc-state-panel v-else-if="backtestError" type="error" :title="t('state.backtestError')" :desc="t('state.descBacktest')" @retry="runBacktest"></qc-state-panel>
                        <qc-state-panel v-else type="empty" icon="bar-chart-3" :title="t('common.emptyTitle')" action-text="去选择策略" action-key="go_strategy"></qc-state-panel>
                    </qc-page-shell>
                    <!-- 5.1.0 (T-5.1.4): 研究历史子页 (实验持久化列表/对比) -->
                    <qc-page-shell v-else-if="currentSubPage === 'research-history'"
                                   title="研究记录" subtitle="因子 IC / 分层 / 扫描 / 回测 的统一实验入口" density="compact">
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
                        <qc-state-panel v-else-if="researchHistoryError" type="error" :title="t('common.errorTitle')" :desc="t('state.descNetwork')" @retry="loadResearchHistory"></qc-state-panel>
                        <qc-state-panel v-else-if="!researchHistory.length" type="empty" icon="flask-conical" :title="t('common.emptyTitle')" action-text="刷新数据" action-key="refresh"></qc-state-panel>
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
                            <!-- 实验列表 (v7.37 / R4-14: 客户端分页 50/页) -->
                            <div v-for="exp in researchHistoryPaged" :key="exp.id" class="card mb-12">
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
                                            <qc-stat-card v-if="exp.summary && exp.summary.ic_mean != null" :value="fmtNum(exp.summary.ic_mean, 4)" label="IC 均值"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.icir != null" :value="fmtNum(exp.summary.icir)" label="ICIR"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.annual_return != null" :value="fmtPct(exp.summary.annual_return)" label="年化"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.max_drawdown != null" :value="fmtPct(exp.summary.max_drawdown)" label="最大回撤"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.sharpe_ratio != null" :value="fmtNum(exp.summary.sharpe_ratio)" label="夏普"></qc-stat-card>
                                            <qc-stat-card v-if="exp.summary && exp.summary.win_rate != null" :value="fmtPct(exp.summary.win_rate)" label="胜率"></qc-stat-card>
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
                            <!-- v7.37 (R4 / R4-14): 分页器 — 50/页, 翻页回顶 -->
                            <div class="qc-pager" v-if="researchHistory.length > 0">
                                <el-button size="small" :disabled="researchHistoryPage <= 1" @click="setResearchHistoryPage(researchHistoryPage - 1)">上一页</el-button>
                                <span class="text-sm-secondary">第 {{ researchHistoryPage }} / {{ researchHistoryPageCount }} 页 · 共 {{ researchHistory.length }} 条</span>
                                <el-button size="small" :disabled="researchHistoryPage >= researchHistoryPageCount" @click="setResearchHistoryPage(researchHistoryPage + 1)">下一页</el-button>
                            </div>
                        </template>
                    </qc-page-shell>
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
                                <qc-virtual-list v-else class="market-review-date-items" :items="marketReviews" :row-height="66" :aria-label="t('a11y.reviewDateList')" :title="t('a11y.dailyReviewList')">
                                    <template #default="{ item }">
                                    <div class="market-review-date-item"
                                         :class="{ 'is-active': item.date === selectedReviewDate }" role="button" tabindex="0"
                                         :aria-current="item.date === selectedReviewDate ? 'true' : null"
                                         :aria-label="t('a11y.viewMarketReview', { date: item.date })"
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
                            <div class="market-review-split-content" role="region" :aria-label="t('a11y.reviewDetail')">
                            <!-- ===== 未选日期: 轻提示 (v7.37 R4-06: 右侧不再重复渲染整张日期列表) ===== -->
                            <template v-if="!selectedReviewDate">
                                <qc-state-panel v-if="marketReviewLoading" type="loading"></qc-state-panel>
                                <qc-state-panel v-else-if="marketReviewError" type="error" :title="t('common.errorTitle')"
                                    :desc="t('state.descNetwork')" @retry="loadMarketReviews"></qc-state-panel>
                                <qc-state-panel v-else-if="!marketReviews.length" type="empty" icon="file-text" :title="t('common.emptyTitle')"
                                    action-text="刷新数据" action-key="refresh" @retry="loadMarketReviews"></qc-state-panel>
                                <div v-else>
                                    <div class="flex-wrap mb-4">
                                        <qc-stat-card icon="file-text" :value="marketReviews.length" label="复盘总数"></qc-stat-card>
                                        <qc-stat-card icon="calendar" :value="marketReviews[0] ? marketReviews[0].date : '—'" label="最新复盘"></qc-stat-card>
                                    </div>
                                    <div class="market-review-pick-hint">
                                        <qc-icon name="file-text" :size="14" /> 从左侧选择日期查看当日复盘详情
                                    </div>
                                </div>
                            </template>

                        <!-- ===== 详情视图 ===== -->
                        <template v-else>
                            <div class="market-review-detail-head">
                                <el-button size="small" @click="backToMarketReviewList">返回列表</el-button>
                                <span class="market-review-detail-date">{{ selectedReviewDate }}</span>
                            </div>
                            <qc-state-panel v-if="marketReviewDetailLoading" type="loading"></qc-state-panel>
                            <qc-state-panel v-else-if="marketReviewDetailError" type="error" :title="t('common.errorTitle')"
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
                </div>`;window.__quantModules=window.__quantModules||{};window.__quantModules.researchPage=window.__quantModules.researchPage||{};window.__quantModules.researchPage.view=window.__quantModules.researchPage.part1+window.__quantModules.researchPage.part2;(function(){const{ref:r,computed:o,watch:b,inject:V}=Vue;window.__quantComponents=window.__quantComponents||{},window.__quantComponents.ResearchPage={name:"qc-research-page",template:window.__quantModules.researchPage.view,setup(){const g=V("qcState"),D=window.__quantModules&&window.__quantModules.researchLexicon||{sid:function(e){return e},status:function(e){return e},mode:function(e){return e},engine:function(e){return e},factor:function(e,t){return t||e},factorWithCategory:function(e,t,c){return(c||e)+"（"+(t||"")+"）"}},I=Vue.ref(!1),P=Vue.ref(!1),E=Object.create(null);function C(e){return E[e]||(E[e]={n:0}),E[e]}const z=15e3;async function T(e,t,c){var _=typeof AbortController<"u"?new AbortController:null,re=null,_t=Object.assign({},t||{});_&&(_t.signal=_.signal,re=setTimeout(function(){try{_.abort()}catch{}},z));try{var us=await fetch(e,_t);return await us.json()}finally{re&&clearTimeout(re)}}function N(e){return!!(e&&(e.name==="AbortError"||e.code===20))}if(!g)return{};const G=r(localStorage.getItem("quant_strategy_mode")==="custom"?"custom":"template"),j=g.workbenchTab||r("manage"),le=r("run");function Y(e){G.value=e;try{localStorage.setItem("quant_strategy_mode",e)}catch{}j.value="manage",g.currentSubPage.value="strategy-workbench"}const J=o(function(){const e=We&&We.value||[];if(e.length){const c=e[0]||{},_=c.name||c.title||"",re=_&&!/^\d{6}(\.|$)/.test(String(_))?_:"";if(re)return"本周研究重点：复盘「"+re+"」，并用跨策略对比检查回撤与夏普是否同步改善。"}const t=B&&B.value||[];return t.length?"本周研究重点：完成 "+t.length+" 个策略的最近一次回测，补齐跨策略对比。":"本周研究重点：先创建或导入一个策略，再运行首次回测。"});function ie(e){try{return localStorage.getItem("quant_last_subpage")===e}catch{return!1}}const X=window.__quantModules&&window.__quantModules.stateCopy&&window.__quantModules.stateCopy.emptyText||function(e){return e==null||e===""?"—":e},B=r([]),p=r(!1),O=r(!1),S=r(""),M=r(""),f=r(""),q=r({}),W=r(!1),Z=r(""),ne=r(""),_e=r([]),H=r([]),F=r(""),Q=r(""),A=r(!0),ye=r(!0),ee=r("20:00"),te=r("default"),U=r(!1),ce=r(""),oe=o(function(){return B.value.find(function(e){return e.id===f.value})||null});async function L(e,t){t=t||{},t.headers=Object.assign({},t.headers||{});const c=localStorage.getItem("quant_token")||"";return c&&(t.headers.Authorization="Bearer "+c),fetch(e,t)}async function xe(){const e=C("strategies"),t=++e.n;p.value=!0,O.value=!1,S.value="",M.value="";try{const c=await T("/api/strategies",{headers:fe()});if(t!==e.n)return;let _=null;Array.isArray(c)?_=c:c&&Array.isArray(c.strategies)?(_=c.strategies,c.warn&&(M.value=String(c.warn))):(O.value=!0,S.value=c&&c.detail?String(c.detail):"策略列表加载失败（接口返回异常）"),_!==null&&(B.value=_,B.value.length&&!f.value&&(f.value=B.value[0].id,Te()))}catch(c){if(t!==e.n)return;console.error("[research] 策略列表加载失败:",c),O.value=!0,S.value=N(c)?"请求超时（15s），请检查后端服务后重试":"策略列表加载失败: "+(c&&c.message||"网络错误")}finally{p.value=!1}}function Te(){const e=oe.value;e&&(q.value={},e.schema.forEach(function(t){q.value[t.key]=t.default}),ne.value="",we(),ae(),$())}async function ae(){if(!f.value){H.value=[];return}try{const e=await L("/api/strategies/"+f.value+"/profiles").then(function(t){return t.json()});H.value=e&&e.data&&e.data.profiles||[],F.value=""}catch(e){console.error("[research] 方案列表加载失败:",e),H.value=[]}}async function ue(){I.value=!0;const e=(Q.value||"").trim();if(!e){window._core&&window._core.showToast("请输入方案名称");return}try{const t=await L("/api/strategies/"+f.value+"/profiles",{method:"POST",body:JSON.stringify({name:e,params:q.value})}).then(function(c){return c.json()});if(t&&t.detail){window._core&&window._core.showToast(String(t.detail));return}Q.value="",await ae(),window._core&&window._core.showToast("方案已保存")}catch(t){console.error("[research] 方案保存失败:",t),window._core&&window._core.showToast("方案保存失败")}}function Re(){const e=H.value.find(function(t){return t.id===F.value});e&&(Object.keys(e.params||{}).forEach(function(t){q.value[t]=e.params[t]}),window._core&&window._core.showToast("已应用方案: "+e.name))}async function ke(){if(F.value)try{await L("/api/strategies/"+f.value+"/profiles/"+F.value,{method:"DELETE"}).then(function(e){return e.json()}),await ae(),window._core&&window._core.showToast("方案已删除")}catch(e){console.error("[research] 方案删除失败:",e)}}async function $(){try{const e=await L("/api/strategies/governance").then(function(_){return _.json()}),c=(e&&e.data&&e.data.strategies||{})[f.value]||{};A.value=c.enabled!==!1,ee.value=c.schedule||"20:00",te.value=c.universe==="all"?"all":"default",ye.value=c.show_in_calendar!==!1,ce.value=c.last_holdings||""}catch(e){console.error("[research] 纳管状态加载失败:",e)}}async function Se(){try{await L("/api/strategies/governance",{method:"PUT",body:JSON.stringify({strategies:function(){const e={};return e[f.value]={enabled:A.value,schedule:ee.value,universe:te.value,show_in_calendar:ye.value},e}()})}).then(function(e){return e.json()}),window._core&&window._core.showToast("纳管设置已更新")}catch(e){console.error("[research] 纳管更新失败:",e)}}async function de(){if(f.value){U.value=!0;try{const e=await L("/api/strategies/"+f.value+"/run-once",{method:"POST",body:JSON.stringify({as_of:Z.value||void 0})}).then(function(t){return t.json()});if(e&&e.detail){window._core&&window._core.showToast(String(e.detail));return}window._core&&window._core.showToast("持仓已生成"),await $()}catch(e){console.error("[research] run-once 失败:",e),window._core&&window._core.showToast("持仓生成失败")}finally{U.value=!1}}}function ge(){ce.value&&window.open(ce.value.replace(/\./g,"/").replace(/^\/?home\/evergreen\/dsh-workspace\/quant-calendar-ops\//,"/api/static/"),"_blank")}function De(){const e=oe.value;if(!e)return;const t=(Q.value||"").trim()||e.name+"-副本";be(t,Object.assign({},q.value)),window._core&&window._core.showToast("已复制为副本方案: "+t)}async function be(e,t){try{await L("/api/strategies/"+f.value+"/profiles",{method:"POST",body:JSON.stringify({name:e,params:t})}).then(function(c){return c.json()}),await ae()}catch(c){console.error("[research] 副本保存失败:",c)}}async function we(){const e=C("runs"),t=++e.n;if(f.value)try{const c=await T("/api/strategies/"+f.value+"/runs?limit=5",{headers:fe()});if(t!==e.n)return;_e.value=Array.isArray(c)?c:[]}catch(c){if(t!==e.n)return;console.error("[research] 运行记录加载失败:",c),_e.value=[]}}const qe=2e3,me=12e4;async function Pe(e,t){const c=Date.now();for(;Date.now()-c<me;){await new Promise(function(_){setTimeout(_,qe)});try{const _=await L("/api/strategies/"+e+"/runs/"+t).then(function(re){return re.json()});if(_&&_.status&&_.status!=="running")return _}catch{}}return{status:"timeout",detail:"运行超时(120s), 请稍后在运行记录中查看结果"}}const l=r([]);async function i(){if(f.value){W.value=!0;try{const e=await L("/api/strategies/"+f.value+"/run",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({params:q.value,as_of:Z.value||void 0})}).then(function(t){return t.json()});if(e&&e.detail)ElementPlus.ElMessage.error(g.t("msg.runFailed",{msg:e.detail}));else if(e&&e.status==="running"&&e.id){ElementPlus.ElMessage.info("策略运行已启动, 请稍候…");const t=await Pe(f.value,e.id);t.status==="success"?(l.value=t.summary&&t.summary.symbols||[],ElementPlus.ElMessage.success(g.t("msg.runDone",{n:t.summary&&t.summary.symbols&&t.summary.symbols.length||0}))):t.status==="timeout"?ElementPlus.ElMessage.warning(t.detail):ElementPlus.ElMessage.error(g.t("msg.runFailed",{msg:t.error||t.detail||"运行失败"})),we()}else e&&e.status==="success"?we():ElementPlus.ElMessage.error(g.t("msg.runFailed",{msg:JSON.stringify(e)}))}catch(e){console.error("[research] 策略运行失败:",e),ElementPlus.ElMessage.error(g.t("msg.runFailed",{msg:e.message}))}finally{W.value=!1}}}const d=r("");function y(e){d.value=d.value===e?"":e}async function m(){if(f.value)try{const e=Object.keys(q.value).map(function(c){return encodeURIComponent(c)+"="+encodeURIComponent(q.value[c])}).join("&"),t=await L("/api/strategies/"+f.value+"/ptrade-code?"+e).then(function(c){return c.json()});t&&t.code?ne.value=t.code:ElementPlus.ElMessage.error(g.t("msg.exportFailed",{msg:t.detail||JSON.stringify(t)}))}catch(e){console.error("[research] PTrade 导出失败:",e),ElementPlus.ElMessage.error(g.t("msg.exportFailed",{msg:e.message}))}}function h(){if(!ne.value)return;const e=document.createElement("textarea");e.value=ne.value,document.body.appendChild(e),e.select();try{document.execCommand("copy")}catch{}document.body.removeChild(e)}const w=window.__quantModules.researchPage.marketReview.create({ref:r,seqOf:C,authHeaders:fe}),{marketReviews:se,marketReviewLoading:K,marketReviewError:Oe,selectedReviewDate:Be,marketReviewDetail:Ue,marketReviewDetailLoading:je}=w,{marketReviewDetailError:$e,loadMarketReviews:Ce,openMarketReview:Ke,toggleMarketReviewDate:a,backToMarketReviewList:n,loadMarketReviewDetail:s}=w,{marketReviewChgClass:u,marketReviewChgText:v,marketReviewSrcEntries:k,fmtPct:Ge,fmtEmotion:kt}=w,ve=window.__quantModules.researchPage.factor.create({ref:r,seqOf:C,withAuth:L,authHeaders:fe,activeStrategyId:f,paramValues:q,activeStrategy:oe,lastRunSymbols:l}),{factorKey:qt,factorIcLoading:xt,factorLayerLoading:Rt,factorIcReport:St,factorLayerResult:Pt,factorOptions:Ct}=ve,{runFactorIc:Mt,runFactorLayer:Et,factorDetail:zt,factorDetailLoading:Tt,runFactorDetail:Dt,sweepGrid:At}=ve,{sweepResult:Ot,sweepMessage:Lt,sweepLoading:It,sweepStability:Nt,runSweep:Bt}=ve,{factorRange:jt,factorIcDegraded:Ht,factorLayerDegraded:Ft,factorDetailDegraded:Vt,sweepDegraded:Jt}=ve,{factorGroupedOptions:Ut,applySweepTemplate:$t}=ve,{renderFactorIcChart:Kt,renderFactorLayerChart:Gt}=ve,{scoreCode:Wt,scoreDims:Yt,scoreConfigDims:Xt,scoreWeights:Zt,scoreVeto:Qt,scoreVetoReason:ea}=ve,{scoreAutoLoading:ta,scoreAutoMsg:aa,prefillFromRun:sa,autoEstimateDims:ra}=ve,{scoreLoading:la,scoreError:ia,scoreResult:na,scoreTopN:ca,scoreDimLabel:oa,scoreDimRows:ua}=ve,{scoreRadarAxes:da,scoreRadarPolygon:ma,loadScoreConfig:dt,runScore:va,exportScore:pa,factorSelectOptions:fa}=ve,Le=window.__quantModules.researchPage.history.create({seqOf:C,state:g,workbenchTab:j}),{researchHistory:We,researchHistoryLoading:ya,researchHistoryError:ga,researchHistoryType:ba,researchHistorySelected:wa,researchDetailId:ha}=Le,{researchCompareRows:_a,researchCompareLoading:ka,researchExportLoading:qa,researchTypeLabel:xa,researchSubjectLabel:Ra,goShortterm:Sa,openResearchHistory:Pa}=Le,{loadResearchHistory:Me,exportResearchHistory:Ca,toggleResearchSelect:Ma,toggleResearchDetail:Ea,runResearchCompare:za,deleteResearchHistory:Ta}=Le,{researchHistoryPage:Da,researchHistoryPaged:Aa,researchHistoryPageCount:Oa,setResearchHistoryPage:La}=Le,{overviewCompareRows:Ia,overviewCompareLoading:Na,loadOverviewCompare:mt,goBacktestFor:Ba,strategyOverview:ja,strategyOverviewLoading:Ha,strategyOverviewError:Fa,strategyOverviewDegraded:Va,overviewKeyword:Ja,overviewSortKey:Ua,overviewOnlyEnabled:$a,strategyCardRows:Ka,loadStrategyOverview:vt,strategyStatusText:Ga,openStrategyManageFor:Wa}=Le;b(function(){return g.currentPage.value+"/"+g.currentSubPage.value},function(e){e==="research/research-overview"&&(xe(),Ce(),et(),nt(),Me(),mt()),e==="research/research-history"&&Me(),e==="research/strategy-workbench"&&(vt(),g.loadBacktestStrategies&&g.loadBacktestStrategies(),g.refreshBacktestRange&&g.refreshBacktestRange()),(e==="research/market-review"||e==="shortterm/market-review")&&!Be.value&&Ce(),e==="research/quant-research"&&(xe(),dt()),e==="research/backtest-history"&&Je()},{immediate:!0}),b(le,function(e){e==="factor"&&Vue.nextTick(function(){Kt(),Gt()})});const Ye=r([]),pe=r(null),he=r(null),pt=r(null),Ae=r(""),Xe=r(!1),Ie=r(!1),x=r(""),Ze=r(""),Qe=r("");function fe(){const e=localStorage.getItem("quant_token")||"";return e?{Authorization:"Bearer "+e,"Content-Type":"application/json"}:{"Content-Type":"application/json"}}async function et(){const e=C("variants"),t=++e.n;try{const c=await T("/api/strategies/variants",{headers:fe()});if(t!==e.n)return;Ye.value=c&&c.data&&c.data.variants||[]}catch(c){if(t!==e.n)return;console.error("[i3a] 加载 variants 失败:",c),Ye.value=[]}}async function Ya(){if(!f.value){x.value="请先在量化研究选择母本策略";return}Ie.value=!0,x.value="";try{const e=await fetch("/api/strategies/"+f.value+"/clone",{method:"POST",headers:fe(),body:JSON.stringify({name:(Q.value||"").trim()||void 0,params:Object.assign({},q.value)})}).then(function(c){return c.json()});if(e&&e.detail){x.value=String(e.detail);return}const t=e&&e.data;t&&t.sid&&(pe.value=t.sid,x.value="已复制为新策略: "+t.name,await et(),await He(t.sid))}catch(e){console.error("[i3a] 复制失败:",e),x.value="复制失败: "+e.message}finally{Ie.value=!1}}async function Xa(e){pe.value=e,x.value="",Ae.value="",await He(e)}async function He(e){try{const t=await fetch("/api/strategies/"+e+"/selection-spec",{headers:fe()}).then(function(c){return c.json()});t&&t.data&&t.data.spec&&(he.value=Object.assign({},t.data.spec),pt.value=t.data.fields,Ze.value=(t.data.spec.industry_scope||[]).join(","),Qe.value=(t.data.spec.market_cap_range||[]).join(","))}catch(t){console.error("[i3a] 加载 spec 失败:",t)}}async function Za(){if(P.value=!0,!(!pe.value||!he.value))try{he.value.industry_scope=Ze.value?Ze.value.split(/[,，]/).map(function(t){return t.trim()}).filter(Boolean):[],he.value.market_cap_range=Qe.value?Qe.value.split(/[,，]/).map(Number).filter(function(t){return!isNaN(t)}):[];const e=await fetch("/api/strategies/"+pe.value+"/selection-spec",{method:"PUT",headers:fe(),body:JSON.stringify({spec:he.value})}).then(function(t){return t.json()});e&&e.data&&e.data.spec&&(he.value=e.data.spec,x.value="SelectionSpec 已保存")}catch(e){console.error("[i3a] 保存 spec 失败:",e),x.value="保存失败"}}async function Qa(){if(!pe.value){x.value="请先选择/创建微调策略";return}Ie.value=!0,x.value="";try{const e=await fetch("/api/strategies/"+pe.value+"/run-once",{method:"POST",headers:fe(),body:"{}"}).then(function(t){return t.json()});x.value=e&&e.detail?String(e.detail):"持仓已生成: "+(e&&e.data&&e.data.symbols||0)+" 只"}catch(e){console.error("[i3a] run-once 失败:",e),x.value="生成持仓失败"}finally{Ie.value=!1}}async function es(){if(!pe.value){x.value="请先选择/创建微调策略";return}he.value||await He(pe.value),Xe.value=!0,x.value="";try{const e=await fetch("/api/strategies/"+pe.value+"/ai-trade-code",{method:"POST",headers:fe(),body:JSON.stringify({spec:he.value})}).then(function(t){return t.json()});if(e&&e.detail){x.value=String(e.detail);return}e&&e.data&&(Ae.value=e.data.code||"",e.data.api_errors&&e.data.api_errors.length?x.value="生成成功(含 API 校验告警 "+e.data.api_errors.length+" 条)":x.value="AI 交易码已生成, 已通过矩阵内校验")}catch(e){console.error("[i3a] AI 交易码失败:",e),x.value="AI 生成失败: "+e.message}finally{Xe.value=!1}}function ts(){if(Ae.value)if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(Ae.value).then(function(){x.value="代码已复制"});else{const e=document.createElement("textarea");e.value=Ae.value,document.body.appendChild(e),e.select(),document.execCommand("copy"),document.body.removeChild(e),x.value="代码已复制"}}const ft=r(""),tt=r(""),at=r([]),Ee=r(""),ze=r(""),R=r(""),st=r(null),rt=r(!1),lt=r(!1),it=r(!1);function Fe(){const e=localStorage.getItem("quant_token")||"";return e?{Authorization:"Bearer "+e,"Content-Type":"application/json"}:{"Content-Type":"application/json"}}async function nt(){const e=C("customs"),t=++e.n;try{const c=await T("/api/strategies/custom",{headers:Fe()});if(t!==e.n)return;at.value=c&&c.data&&c.data.customs||[]}catch(c){if(t!==e.n)return;console.error("[i3b] 加载自定义策略失败:",c),at.value=[]}}async function as(){if(!tt.value.trim()){R.value="请描述策略思路";return}rt.value=!0,R.value="";try{const e=await fetch("/api/strategies/custom",{method:"POST",headers:Fe(),body:JSON.stringify({name:ft.value.trim()||"自定义策略",prompt:tt.value})}).then(function(t){return t.json()});if(e&&e.detail){R.value=String(e.detail);return}e&&e.data&&(ze.value=e.data.code||"",R.value="AI 代写成功: "+e.data.sid+(e.data.api_errors&&e.data.api_errors.length?" (API 告警 "+e.data.api_errors.length+" 条)":" (校验通过)"),await nt())}catch(e){console.error("[i3b] AI 代写失败:",e),R.value="AI 代写失败: "+e.message}finally{rt.value=!1}}async function ss(){if(Ee.value)try{const e=await fetch("/api/strategies/custom/"+Ee.value+"/code",{headers:Fe()}).then(function(t){return t.json()});e&&e.data&&(ze.value=e.data.code||"",R.value="")}catch(e){console.error("[i3b] 读取代码失败:",e)}}async function rs(){if(!Ee.value){R.value="请先选择自定义策略";return}const e=window.__quantModules&&window.__quantModules.researchJobs;if(!e){R.value="任务客户端未加载, 请刷新页面";return}lt.value=!0,R.value="";try{const t=await e.run("custom_backtest",{sid:Ee.value,body:{}},function(c,_){R.value=_||"回测中 "+c+"%"});t&&t.data?(st.value=t.data,R.value="回测完成"):R.value=t&&t.detail||"回测失败"}catch(t){console.error("[i3b] 回测失败:",t),R.value=t.cancelled?"已取消":"回测失败: "+t.message}finally{lt.value=!1}}async function ls(){if(!Ee.value){R.value="请先选择自定义策略";return}it.value=!0,R.value="";try{const e=await fetch("/api/strategies/custom/"+Ee.value+"/ai-optimize",{method:"POST",headers:Fe(),body:JSON.stringify({backtest:st.value})}).then(function(t){return t.json()});if(e&&e.detail){R.value=String(e.detail);return}e&&e.data&&(ze.value=e.data.code||"",R.value="AI 优化完成"+(e.data.api_errors&&e.data.api_errors.length?" (API 告警 "+e.data.api_errors.length+" 条)":" (校验通过)"))}catch(e){console.error("[i3b] AI 优化失败:",e),R.value="AI 优化失败: "+e.message}finally{it.value=!1}}function is(){if(ze.value)if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(ze.value).then(function(){R.value="代码已复制"});else{const e=document.createElement("textarea");e.value=ze.value,document.body.appendChild(e),e.select(),document.execCommand("copy"),document.body.removeChild(e),R.value="代码已复制"}}const ct=Vue.ref([]),ot=Vue.ref(!1),ut=Vue.ref(!1),yt=Vue.ref(30),Ve=Vue.ref([]),gt=Vue.ref(!1);function bt(){const e=window.__quantModules&&window.__quantModules.core||{};return typeof e.authHeaders=="function"?e.authHeaders():{}}function Ne(){return window.ElementPlus||{}}async function wt(e){if(!Ne().ElMessageBox)return!1;try{return await Ne().ElMessageBox.confirm(e,"确认删除",{type:"warning"}),!0}catch{return!1}}function ht(e){Ne().ElMessage&&Ne().ElMessage.error&&Ne().ElMessage.error(e)}function ns(e){const t=e?ct.value.filter(function(c){return c.id&&!c.legacy}).map(function(c){return c.id}):[];Ve.value=t}async function cs(e){if(!(!e||!e.id||e.legacy)&&await wt("确定删除该条回测结果？删除后不可恢复。"))try{const t=await T("/api/strategies/research-history/"+encodeURIComponent(e.id),{method:"DELETE",headers:bt()});if(!t||!t.deleted)throw new Error(t&&t.detail||"删除失败");await Je(),typeof Me=="function"&&await Me()}catch(t){console.error("[backtest] 删除失败:",t),ht("删除失败: "+t.message)}}async function os(){const e=(Ve.value||[]).slice(0,50);if(e.length&&await wt("确定删除选中的 "+e.length+" 条回测结果？删除后不可恢复。"))try{if(!await T("/api/strategies/research-history/batch-delete",{method:"POST",headers:bt(),body:JSON.stringify({ids:e})}))throw new Error("删除失败");Ve.value=[],gt.value=!1,await Je(),typeof Me=="function"&&await Me()}catch(t){console.error("[backtest] 批量删除失败:",t),ht("批量删除失败: "+t.message)}}async function Je(){const e=C("btHistory"),t=++e.n;ot.value=!0,ut.value=!1;try{const c=window.__quantModules&&window.__quantModules.core||{},_=typeof c.authHeaders=="function"?c.authHeaders():{},re=await T("/api/backtest/history?days="+yt.value,{headers:_});if(t!==e.n)return;ct.value=re&&re.data||[]}catch(c){if(t!==e.n)return;console.error("[backtest] 回测历史加载失败:",c),ut.value=!0}finally{ot.value=!1}}return{...g,strategyManageMode:G,openStrategyManage:Y,researchWeeklyFocus:J,isRecentEntry:ie,emptyText:X,workbenchTab:j,qrTab:le,btHistory:ct,btHistoryLoading:ot,btHistoryError:ut,btHistoryDays:yt,loadBtHistory:Je,btHistorySelected:Ve,btAllSelected:gt,toggleBtSelectAll:ns,deleteBtHistory:cs,batchDeleteBtHistory:os,researchHistory:We,researchHistoryLoading:ya,researchHistoryError:ga,researchHistoryType:ba,researchHistorySelected:wa,researchDetailId:ha,researchCompareRows:_a,researchCompareLoading:ka,researchHistoryPage:Da,researchHistoryPaged:Aa,researchHistoryPageCount:Oa,setResearchHistoryPage:La,researchTypeLabel:xa,researchSubjectLabel:Ra,goShortterm:Sa,openResearchHistory:Pa,loadResearchHistory:Me,researchExportLoading:qa,exportResearchHistory:Ca,toggleResearchSelect:Ma,toggleResearchDetail:Ea,runResearchCompare:za,deleteResearchHistory:Ta,marketReviews:se,marketReviewLoading:K,marketReviewError:Oe,selectedReviewDate:Be,marketReviewDetail:Ue,marketReviewDetailLoading:je,marketReviewDetailError:$e,loadMarketReviews:Ce,openMarketReview:Ke,toggleMarketReviewDate:a,backToMarketReviewList:n,loadMarketReviewDetail:s,marketReviewChgClass:u,marketReviewChgText:v,marketReviewSrcEntries:k,fmtPct:Ge,fmtEmotion:kt,strategies:B,strategiesLoading:p,strategiesError:O,strategiesErrorDetail:S,strategiesWarn:M,activeStrategyId:f,activeStrategy:oe,paramValues:q,strategyRunning:W,ptradeCode:ne,strategyRuns:_e,savingProfile:I,variantSaving:P,loadStrategies:xe,onStrategyChange:Te,runActiveStrategy:i,exportActivePtradeCode:m,copyPtradeCode:h,profiles:H,profileSelect:F,profileName:Q,loadProfiles:ae,saveProfile:ue,applyProfile:Re,deleteProfile:ke,govEnabled:A,govSchedule:ee,govUniverse:te,govRunning:U,lastHoldings:ce,LX:D,loadGov:$,updateGov:Se,runOnceActive:de,openLastHoldings:ge,cloneStrategy:De,govShowCalendar:ye,factorKey:qt,factorIcLoading:xt,factorLayerLoading:Rt,factorIcReport:St,factorLayerResult:Pt,factorOptions:Ct,runFactorIc:Mt,runFactorLayer:Et,factorDetail:zt,factorDetailLoading:Tt,runFactorDetail:Dt,variants:Ye,variantSelected:pe,variantSpec:he,specFields:pt,aiCode:Ae,aiCodeLoading:Xe,variantBusy:Ie,variantMsg:x,loadVariants:et,cloneNewStrategy:Ya,selectVariant:Xa,loadVariantSpec:He,saveVariantSpec:Za,runVariantOnce:Qa,genVariantAiCode:es,copyVariantCode:ts,customName:ft,customPrompt:tt,customs:at,customSelected:Ee,customCode:ze,customMsg:R,customBtResult:st,customGenLoading:rt,customBtLoading:lt,customOptLoading:it,loadCustoms:nt,genCustomCode:as,loadCustomCode:ss,runCustomBacktest:rs,runCustomOptimize:ls,copyCustomCode:is,sweepGrid:At,sweepResult:Ot,sweepMessage:Lt,sweepLoading:It,sweepStability:Nt,runSweep:Bt,factorRange:jt,factorIcDegraded:Ht,factorLayerDegraded:Ft,factorDetailDegraded:Vt,sweepDegraded:Jt,factorGroupedOptions:Ut,applySweepTemplate:$t,expandedRunId:d,toggleRunDetail:y,scoreCode:Wt,scoreDims:Yt,scoreConfigDims:Xt,scoreWeights:Zt,scoreVeto:Qt,scoreVetoReason:ea,scoreLoading:la,scoreError:ia,scoreResult:na,scoreTopN:ca,scoreDimLabel:oa,scoreDimRows:ua,scoreRadarAxes:da,scoreRadarPolygon:ma,loadScoreConfig:dt,runScore:va,exportScore:pa,factorSelectOptions:fa,lastRunSymbols:l,scoreAutoLoading:ta,scoreAutoMsg:aa,prefillFromRun:sa,autoEstimateDims:ra,overviewCompareRows:Ia,overviewCompareLoading:Na,loadOverviewCompare:mt,goBacktestFor:Ba,strategyOverview:ja,strategyOverviewLoading:Ha,strategyOverviewError:Fa,strategyOverviewDegraded:Va,overviewKeyword:Ja,overviewSortKey:Ua,overviewOnlyEnabled:$a,strategyCardRows:Ka,loadStrategyOverview:vt,strategyStatusText:Ga,openStrategyManageFor:Wa}}}})();
