(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.shorttermPage=window.__quantModules.shorttermPage||{},window.__quantModules.shorttermPage.tour={create:function(Z){const{ref:l,computed:E,currentSubPage:n}=Z,p=window.QuantOnboarding,h=l(!1),_=l(p?p.createShorttermTourState():{stepIndex:0,completed:!1,dismissed:!1,updatedAt:0}),R=E(function(){return p&&p.shorttermTourSteps()[_.value.stepIndex]||{key:"",title:"",desc:""}}),m=E(function(){return p?p.shorttermTourProgress(_.value):{done:0,total:3,pct:0}}),b=E(function(){return _.value.stepIndex>=2});function V(){if(p){var u=null;try{u=localStorage.getItem("qc_shortterm_tour")}catch{}if(u){var g=p.parseState(u);g&&(_.value=g)}}}function q(){if(p){var u=JSON.stringify(_.value);try{localStorage.setItem("qc_shortterm_tour",u)}catch{}try{fetch("/api/user_config/preferences",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({preferences:{shortterm_tour:u}})}).catch(function(){})}catch{}}}function M(){window.__quantGuideModalsEnabled===!0&&p&&n.value==="overview"&&(V(),p.shorttermTourShouldShow(_.value)&&(h.value=!0))}function C(){_.value=p.shorttermTourNext(_.value),q()}function S(){_.value=p.shorttermTourComplete(_.value),q(),h.value=!1}function L(){_.value=p.shorttermTourDismiss(_.value),q(),h.value=!1}return{shorttermTourVisible:h,shorttermTourState:_,shorttermTourStep:R,shorttermTourProg:m,shorttermTourIsLast:b,maybeShowShorttermTour:M,shorttermTourNext:C,shorttermTourFinish:S,shorttermTourSkip:L}}}})();(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.shorttermPage=window.__quantModules.shorttermPage||{},window.__quantModules.shorttermPage.sentiment={create:function(Z){const{ref:l,computed:E,cachedGet:n,fmtPct:p,fmtAmount:h}=Z,_=l({benchmark:null,hot:null,anomaly:null}),R=l(!1),m=l(!1),b=l(""),V=l("竞价 60s / 榜单 5min 刷新；数据源同花顺（T2 周边）"),q=l([]),M=l(!1),C=l(!1),S=l(""),L=l("fuyao"),u=l(null),g=l(!1),z=l(!1),D=l(""),N=l(!1),F=l(null),P=l(!1),j=l(!1),I=l("");async function K(f){R.value=!0,m.value=!1;try{const i=await Promise.all([n("/api/shortterm/auction",f).catch(function(){return null}),n("/api/shortterm/hot-list?period=day&limit=10",f).catch(function(){return null}),n("/api/shortterm/anomaly?page=1&size=5",f).catch(function(){return null})]),o=i[0],c=i[1],d=i[2];(!o||o.available===!1)&&(!c||c.available===!1)?(m.value=!0,b.value=o&&o.reason||c&&c.reason||"该数据未启用（可在系统配置中开启）"):_.value={benchmark:o&&o.benchmark||null,hot:c&&(c.hot||null),anomaly:d&&d.available!==!1?d:null}}catch{m.value=!0,b.value="数据加载失败，请检查服务后重试"}finally{R.value=!1}}const v=l(null),Q=l(!1),H=l(!1),B=l("");async function U(f){Q.value=!0,H.value=!1;const i=function(o){return n(o,f).catch(function(){return null})};try{const o=await Promise.all([i("/api/research/pit-audit"),i("/api/research/backtest-lab?lookback=20&top_k=10")]),c=o[0]||null,d=o[1]||null;c&&c.available||d&&d.available?v.value={audit:c,backtest:d}:(v.value=null,H.value=!0,B.value=c&&c.reason||d&&d.reason||"该数据未启用")}catch{v.value=null,H.value=!0,B.value="加载失败，请检查服务后重试"}finally{Q.value=!1}}const J=E(function(){const f=v.value||{},i=f.audit||{},o=f.backtest||{},c=o.full||{},d=function(k){return k==null?"—":k+"%"};return[{title:"PIT 审计",hint:"审计通过只说明当前检查项无异常，不构成对结果正确性的担保",items:[w("结论",i.passed?"通过":"未通过"),w("检查项 / 失败",(i.total||0)+" / "+(i.failed||0)),w("目标日",i.target_date||"—")]},{title:"动量回测（全样本）",hint:"t 日收盘出信号，收益自 t+1 起计",items:[w("总收益",d(c.total_return)),w("年化",d(c.annual_return)),w("Sharpe",c.sharpe==null?"—":c.sharpe),w("最大回撤",d(c.max_drawdown))]},{title:"样本内外",hint:"样本内外同一套参数，不做样本外调参",items:[w("样本内",d((o.in_sample||{}).total_return)),w("样本外",d((o.out_of_sample||{}).total_return)),w("切分点",o.split&&(o.split.out_of_sample||[])[0]||"—")]}]});async function W(f){P.value=!0,j.value=!1;const i=function(o){return n(o,f).catch(function(){return null})};try{const o=await Promise.all([i("/api/research/sentiment-pulse"),i("/api/research/lhb-topology?days=3"),i("/api/research/attention-resonance?window=5")]),c=o[0]||null,d=o[1]||null,k=o[2]||null;c&&c.available||d&&d.available||k&&k.available?F.value={sentiment:c,topology:d,resonance:k}:(F.value=null,j.value=!0,I.value=c&&c.reason||d&&d.reason||k&&k.reason||"该数据未启用")}catch{F.value=null,j.value=!0,I.value="加载失败，请检查服务后重试"}finally{P.value=!1}}function w(f,i,o,c){return{k:f,v:i,cls:o||"",hint:c||""}}const X=E(function(){const f=F.value||{},i=f.sentiment||{},o=f.topology||{},c=f.resonance||{},d=i.counts||{},k=function(A){return A==null?"—":p(A*100)};return[{title:"涨停结构",hint:"",items:[w("涨停 / 连板",(d.limit_up_count==null?"—":d.limit_up_count)+" / "+(d.consec_count==null?"—":d.consec_count)),w("最高板",d.max_boards==null?"—":d.max_boards),w("早封率",k(i.early_seal_rate)),w("封单留存",i.seal_retention==null?"—":i.seal_retention)]},{title:"涨停原因 Top5",hint:"",items:(i.reasons||[]).slice(0,5).map(function(A){return w(A.token,A.count)})},{title:"龙虎榜概念（近3日）",hint:o.conservation_ok===void 0?"":"守恒校验："+(o.conservation_ok?"通过":"未通过"),items:(o.concepts||[]).slice(0,5).map(function(A){return w(A.concept,h(A.cum_net),A.cum_net>=0?"up":"down")})},{title:"热榜共振（5日）",hint:"同期同向不代表因果，不能当预测信号",items:[w("秩相关",c.spearman==null?"—":c.spearman),w("判定",c.verdict_text||"—"),w("上涨占比",k(c.up_ratio))]}]});async function ce(f){g.value=!0,z.value=!1;try{const i="/api/research/industry-strength"+(f?"?refresh=1":""),o=await n(i,f);o&&o.available?(u.value=o,N.value=!!o.stale):(u.value=null,z.value=!0,D.value=o&&o.reason||"该数据未启用（可在系统配置中开启）")}catch{u.value=null,z.value=!0,D.value="加载失败，请检查服务后重试"}finally{g.value=!1}}async function te(f){M.value=!0,C.value=!1;try{const i=await n("/api/events/flash?limit=15",f);i&&i.available?(q.value=i.rows||[],L.value=i.source||"fuyao"):(q.value=[],C.value=!0,S.value=i&&i.reason||"事件源暂不可用")}catch{q.value=[],C.value=!0,S.value="事件加载失败"}finally{M.value=!1}}return{pulse:F,pulseLoading:P,pulseError:j,pulseReason:I,pulseGroups:X,loadPulse:W,lab:v,labLoading:Q,labError:H,labReason:B,labBlocks:J,loadLab:U,industry:u,industryLoading:g,industryError:z,industryReason:D,industryStale:N,loadIndustryStrength:ce,sentiment:_,sentimentLoading:R,sentimentError:m,sentimentReason:b,sentimentCaliber:V,eventsRows:q,eventsLoading:M,eventsError:C,eventsReason:S,eventsSource:L,loadSentiment:K,loadEventsFlash:te}}}})();(function(){window.__quantModules=window.__quantModules||{},window.__quantModules.shorttermPage=window.__quantModules.shorttermPage||{},window.__quantModules.shorttermPage.cache={create:function(Z){const{authHeaders:l}=Z,E=window.__qcShorttermCache=window.__qcShorttermCache||{map:{},order:[],inflight:{},max:120},n=E.map,p=E.order,h=E.inflight,_=E.max,R=60*1e3,m=600*1e3,b=300*1e3,V=2500;function q(u){const g=String(u);return/\/api\/shortterm\/dates\/summary/.test(g)?b:/\/api\/(research|dwh)\//.test(g)?m:R}function M(u,g){const z=Date.now(),D=n[u];if(!g&&D&&z-D.ts<q(u))return Promise.resolve(D.data);if(h[u])return h[u];const N=typeof AbortController<"u"?new AbortController:null,F=N?setTimeout(function(){N.abort()},V):null,P={headers:l()};N&&(P.signal=N.signal);const j=fetch(u,P).then(function(I){return I.json()}).then(function(I){for(n[u]||p.push(u),n[u]={ts:Date.now(),data:I};p.length>_;){const K=p.shift();delete n[K]}return I}).finally(function(){F&&clearTimeout(F),delete h[u]});return h[u]=j,j}function C(u,g){for(n[u]||p.push(u),n[u]={ts:Date.now(),data:g};p.length>_;){const z=p.shift();delete n[z]}return g}function S(){return{entries:Object.keys(n).length,inflight:Object.keys(h).length}}function L(){return Object.keys(n).forEach(function(u){delete n[u]}),p.length=0,!0}return{cachedGet:M,put:C,cacheSnapshot:S,cacheClear:L,cacheTtl:q}}}})();window.__quantModules=window.__quantModules||{};window.__quantModules.shorttermPage=window.__quantModules.shorttermPage||{};window.__quantModules.shorttermPage.part1=`
                <div v-if="currentPage === 'shortterm'" key="shortterm" class="qc-density-compact shortterm-page-root">
                    <!-- 复盘看板 (V5.2.1 落地页: 硬指标卡 + 市场事实 + 验证条件 + 近5日热度) -->
                    <div v-if="currentSubPage === 'overview'" class="shortterm-split" data-split-root>
                        <!-- V5.15 (F7): 左列表 — 最近交易日核心指标摘要 (默认选中最近一天) -->
                        <div class="shortterm-date-list">
                            <div class="shortterm-date-list-head">
                                <span>复盘日历</span>
                                <el-button size="small" text @click="loadDateList" aria-label="刷新日期列表"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                            <!-- v7.35 (R2 / PAG-04): 加载用骨架, 空态带行动 -->
                            <div v-if="dateListLoading" class="shortterm-date-skeleton" aria-busy="true" aria-label="加载复盘日期">
                                <div v-for="i in 4" :key="i" class="skeleton skeleton-text"></div>
                            </div>
                            <div v-else-if="dateList.length === 0" class="color-secondary shortterm-date-empty">
                                <span>暂无已抓取日期</span>
                                <el-button size="small" text @click="loadDateList">刷新</el-button>
                            </div>
                            <!-- 6.3.1 (T-6.3.1.2): 复盘日历逐交易日累积可超 200 行 → 虚拟滚动 (行高常量 66px, 见 layout.css) -->
                            <qc-virtual-list v-else class="shortterm-date-items" :items="dateList" :row-height="66" :aria-label="t('a11y.shorttermDateList')">
                                <template #default="{ item: d }">
                                <div class="shortterm-date-item"
                                    :class="{ 'is-active': d.date === shortDate }" role="button" tabindex="0"
                                    :aria-current="d.date === shortDate ? 'true' : null"
                                    @click="pickDate(d.date)"
                                    @keydown.enter.prevent="pickDate(d.date)"
                                    @keydown.space.prevent="pickDate(d.date)">
                                    <div class="shortterm-date-item-date">{{ d.date }}</div>
                                    <div class="shortterm-date-item-meta">
                                        <span>赚钱 <b :class="riseFall(d.money_effect)">{{ fmtPct(d.money_effect) }}</b></span>
                                        <span>情绪 <b :class="(d.emotion_score != null && d.emotion_score >= 0.8) ? 'meta-emotion-hot' : ((d.emotion_score != null && d.emotion_score < 0.6) ? 'meta-emotion-cold' : '')">{{ d.emotion_score != null ? d.emotion_score.toFixed(2) : '—' }}</b></span>
                                        <span>涨停 <b>{{ d.zt_count }}</b></span>
                                    </div>
                                </div>
                                </template>
                            </qc-virtual-list>
                        </div>
                        <div class="split-divider" data-split-resize></div>
                        <!-- 右看板 (原 overview 内容) -->
                        <div class="shortterm-split-content card">
                        <!-- V5.3.0 (T-5.3.1.3): 短线复盘 3 步新手引导 (首次进入, 可跳过) -->
                        <div v-if="shorttermTourVisible" class="onboarding-overlay" role="dialog" aria-modal="true" aria-labelledby="shortterm-tour-title">
                            <div class="onboarding-card">
                                <div class="onboarding-head">
                                    <div class="onboarding-step-badge">{{ shorttermTourState.stepIndex + 1 }} / 3</div>
                                    <div class="onboarding-progress-track" aria-hidden="true">
                                        <div class="onboarding-progress-fill" :style="{ width: shorttermTourProg.pct + '%' }"></div>
                                    </div>
                                </div>
                                <div class="onboarding-title" id="shortterm-tour-title">{{ shorttermTourStep.title }}</div>
                                <div class="onboarding-desc">{{ shorttermTourStep.desc }}</div>
                                <div class="onboarding-actions">
                                    <el-button size="small" text @click="shorttermTourSkip" aria-label="跳过短线引导">跳过</el-button>
                                    <el-button v-if="!shorttermTourIsLast" size="small" type="primary" @click="shorttermTourNext">下一步</el-button>
                                    <el-button v-else size="small" type="primary" @click="shorttermTourFinish">开始使用</el-button>
                                </div>
                            </div>
                        </div>
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作区 · v7.31 (B2): 走 FilterBar 契约 -->
                        <qc-filter-bar :fields="[{ key: 'date', label: '交易日' }]">
                            <template #date>
                                <el-date-picker v-model="shortDate" type="date" value-format="YYYY-MM-DD" size="small" placeholder="选择交易日" @change="loadOverview"></el-date-picker>
                            </template>
                            <template #actions>
                                <el-button size="small" aria-label="刷新数据" @click="refreshCurrent"><qc-icon name="refresh" :size="14" /></el-button>
                            </template>
                        </qc-filter-bar>
                        <qc-state-panel v-if="overviewLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="overviewError" type="error" :title="overviewErrTitle" :desc="overviewErrDesc" @retry="loadOverview"></qc-state-panel>
                        <template v-else-if="overview">
                            <!-- V5.2.4 (T-5.2.46): 数据新鲜度状态条 -->
                            <div class="flex-c-gap-12 mb-4">
                                <span class="text-xs-tertiary">数据日期: {{ overview.date }}</span>
                                <span class="tag-chip" :class="sessionStatusClass">{{ sessionStatusText }}</span>
                            </div>
                            <div class="mb-4">
                                <div class="flex-c-gap-12 mb-2">
                                    <div class="text-base-secondary">AI 盘面研判</div>
                                    <el-button size="small" type="primary" :loading="reviewRunning" @click="runReview">{{ review && review.available ? '重新生成' : '生成' }}</el-button>
                                </div>
                                <qc-state-panel v-if="reviewRunning" type="loading"></qc-state-panel>
                                <div v-else-if="review && review.available" class="card">
                                    <div class="stat-value stat-value-lg">{{ review.emotion_level ? '情绪档位: ' + review.emotion_level : '情绪档位: —' }}</div>
                                    <div class="mt-4">{{ review.summary || '—' }}</div>
                                    <div v-if="review.active_directions && review.active_directions.length" class="mt-4">
                                        <div class="text-base-secondary mb-2">活跃方向 <span class="text-xs-tertiary">(点击跳板块资金)</span></div>
                                        <span v-for="d in review.active_directions" :key="d" class="tag-chip mr-4 stock-link" @click="gotoSector(d)">{{ d }}</span>
                                    </div>
                                    <div v-if="review.risks && review.risks.length" class="mt-4 text-xs-tertiary">风险: {{ review.risks.join('；') }}</div>
                                </div>
                                <div v-else-if="review" class="text-xs-tertiary">{{ review.reason || '暂无复盘, 点击生成' }}</div>
                                <div v-if="review && review.available" class="mt-4 flex-c-gap-12">
                                    <el-input v-model="chatQuestion" size="small" placeholder="追问复盘... (Enter 发送)" @keyup.enter="sendChat"></el-input>
                                    <el-button size="small" :loading="chatLoading" @click="sendChat">发送</el-button>
                                </div>
                                <div v-if="chatAnswer" class="mt-4 text-xs-tertiary">{{ chatAnswer }}</div>
                            </div>

                            <!-- V5.2.6 (T-5.2.50): 指标降级时显示 reason, 不静默 — -->
                            <div v-if="emotionNotice" class="text-xs-tertiary mb-4"><qc-icon name="alert-triangle" :size="14" /> {{ emotionNotice }}</div>
                            <div class="flex-wrap mb-4">
                                <qc-stat-card :value="fmtPct(overview.emotion.money_effect && overview.emotion.money_effect.avg)" label="赚钱效应均值"><div class="stat-sub">{{ moneySource }}</div></qc-stat-card>
                                <qc-stat-card :value="fmtPct(overview.emotion.money_effect && overview.emotion.money_effect.median)" label="赚钱效应中位数"><div class="stat-sub">翻红率 {{ pct(overview.emotion.money_effect && overview.emotion.money_effect.positive_rate) }}</div></qc-stat-card>
                                <qc-stat-card :value="pct(promotion1to2)" label="晋级率 1进2"><div class="stat-sub">整体 {{ pct(overview.emotion.promotion && overview.emotion.promotion.overall && overview.emotion.promotion.overall.rate) }}</div></qc-stat-card>
                                <qc-stat-card :value="fmtPct(overview.emotion.consec_premium && overview.emotion.consec_premium.avg)" label="连板溢价"><div class="stat-sub">昨日2板+承接</div></qc-stat-card>
                                <qc-stat-card :value="cycleScore" label="情绪周期"><div class="stat-sub">{{ cycleTrend }}</div></qc-stat-card>
                            </div>

                            <div class="text-base-secondary mb-2">市场事实</div>
                            <div v-if="factsNotice" class="text-xs-tertiary mb-4"><qc-icon name="alert-triangle" :size="14" /> {{ factsNotice }}</div>
                            <div class="flex-wrap mb-4">
                                <qc-stat-card :value="pct(overview.facts.seal_quality && overview.facts.seal_quality.broken_rate)" label="封板质量"><div class="stat-sub">炸板率 · 早盘封板 {{ pct(overview.facts.seal_quality && overview.facts.seal_quality.early_seal_rate) }}</div></qc-stat-card>
                                <qc-stat-card :value="overview.facts.loss_effect && overview.facts.loss_effect.down_limit_count != null ? overview.facts.loss_effect.down_limit_count : '—'" label="亏钱效应"><div class="stat-sub">跌停家数</div></qc-stat-card>
                                <qc-stat-card :value="pct(overview.facts.feedback_matrix && overview.facts.feedback_matrix.relimit)" label="反馈矩阵"><div class="stat-sub">再涨停 {{ pct(overview.facts.feedback_matrix && overview.facts.feedback_matrix.red) }} 翻红</div></qc-stat-card>
                            </div>

                            <div class="text-base-secondary mb-2">明日验证条件 (成立 {{ overview.summary.hit }}/{{ overview.summary.total }})</div>
                            <div class="table-container mb-4">
                                <el-table :data="showAllConditions ? overview.conditions : overview.conditions.slice(0, 4)" size="small">
                                    <el-table-column prop="label" label="指标" width="130"></el-table-column>
                                    <el-table-column label="当前" width="90" align="right"><template #default="s">{{ fmtCond(s.row.current, s.row.unit) }}</template></el-table-column>
                                    <el-table-column label="阈值" width="90" align="right"><template #default="s">{{ fmtCond(s.row.threshold, s.row.unit) }}</template></el-table-column>
                                    <el-table-column label="核验" width="90"><template #default="s"><span :class="verdictClass(s.row.verdict)">{{ s.row.verdict }}</span></template></el-table-column>
                                    <el-table-column label="说明" min-width="170"><template #default="s">{{ s.row.note }}</template></el-table-column>
                                </el-table>
                                <el-button v-if="overview.conditions.length > 4" size="small" text type="primary" @click="showAllConditions = !showAllConditions">
                                    {{ showAllConditions ? '收起' : ('展开其余 ' + (overview.conditions.length - 4) + ' 项') }}
                                </el-button>
                            </div>

                            <div class="text-base-secondary mb-2">近5日热度与龙头</div>
                            <div v-if="overview.weekly && overview.weekly.available">
                                <div class="flex-wrap mb-4">
                                    <span v-for="t in overview.weekly.top" :key="t.industry" class="tag-chip mr-4 mb-4">{{ t.industry }} {{ t.count }}</span>
                                </div>
                                <div class="text-xs-tertiary">{{ overview.weekly.note }}</div>
                            </div>
                            <div v-else class="text-xs-tertiary mb-4">{{ overview.weekly && overview.weekly.reason ? overview.weekly.reason : '近5日热度不可用' }}</div>
                        </template>
                        </div>
                    </div>

                    <!-- 涨停复盘 -->
                    <div v-if="currentSubPage === 'ztpool'" class="card">
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作区 -->
                        <qc-filter-bar :fields="[{ key: 'date', label: '交易日' }]">
                            <template #date>
                                <el-date-picker v-model="shortDate" type="date" value-format="YYYY-MM-DD" size="small" placeholder="选择交易日" @change="loadPools"></el-date-picker>
                            </template>
                            <template #actions>
                                <el-button size="small" aria-label="刷新数据" @click="refreshCurrent"><qc-icon name="refresh" :size="14" /></el-button>
                                <span class="text-xs-tertiary" v-if="pools && pools.settled === false"><qc-icon name="alert-triangle" :size="14" /> 未收盘, 数据可能不完整</span>
                                <!-- v6.8.0 (D4): 涨停口径角标 —— 家数与徽标同源(均读 pools.meta.zt) -->
                                <span class="text-xs-tertiary" v-if="pools && pools.meta && pools.meta.zt && pools.meta.zt.include_st !== undefined">
                                    口径 {{ pools.meta.zt.include_st ? '含 ST' : '不含 ST' }}
                                    <template v-if="pools.meta.zt.source">· 来源 {{ pools.meta.zt.source }}</template>
                                </span>
                            </template>
                        </qc-filter-bar>
`;window.__quantModules=window.__quantModules||{};window.__quantModules.shorttermPage=window.__quantModules.shorttermPage||{};window.__quantModules.shorttermPage.part2=`                        <!-- v7.18 (FR-1001): 表格页用骨架屏替代转圈 —— 加载期间保持版式轮廓, 与"空数据"可区分 -->
                        <qc-skeleton-table v-if="poolLoading" :rows="5" :cols="4" label="涨停池加载中"></qc-skeleton-table>
                        <qc-state-panel v-else-if="poolError" type="error" :title="poolErrTitle" :desc="poolErrDesc" @retry="loadPools"></qc-state-panel>
                        <qc-state-panel v-else-if="pools && !hasAnyPool" type="empty" icon="inbox" :title="t('state.emptyPool')" :desc="t('state.descEmptyPool')" action-text="去配置数据池" action-key="go_datasource"></qc-state-panel>
                        <div v-else-if="pools">
                            <div class="flex-wrap mb-4">
                                <qc-stat-card icon="trending-up" :value="pools.ladder && pools.ladder.highest != null ? pools.ladder.highest + ' 板' : '—'" label="最高板"></qc-stat-card>
                                <qc-stat-card icon="layers" :value="ladderText" label="梯队"></qc-stat-card>
                                <qc-stat-card icon="rocket" :value="(pools.zt ? pools.zt.length : '—') + ' 家'" label="涨停"></qc-stat-card>
                                <qc-stat-card icon="alert-triangle" :value="(pools.zb ? pools.zb.length : '—') + ' 家'" label="炸板"></qc-stat-card>
                                <qc-stat-card icon="trending-down" :value="(pools.dt ? pools.dt.length : '—') + ' 家'" label="跌停"></qc-stat-card>
                            </div>
                            <div v-if="pools.ladder && pools.ladder.note" class="text-xs-tertiary mb-4">{{ pools.ladder.note }}</div>
                            <!-- v7.31 (B2): 梯队分布图走 ChartCard 契约 -->
                            <qc-chart-card v-if="pools.ladder && Object.keys(pools.ladder.tiers || {}).length"
                                           class="mb-4" title="连板梯队分布" unit="家" aspect="auto">
                                <div id="shorttermLadderChart" style="height:170px;width:100%"></div>
                            </qc-chart-card>

                            <div class="flex-c-gap-12 mb-2">
                                <div class="text-base-secondary">涨停池 ({{ (pools.zt || []).length }} 家)</div>
                                <span v-if="ztBoardFilter" class="tag-chip is-institution">已筛选 {{ ztBoardFilter }} 板 <span role="button" tabindex="0" aria-label="清除筛选" style="cursor:pointer;display:inline-flex" @click="clearBoardFilter" @keydown.enter.prevent="clearBoardFilter" @keydown.space.prevent="clearBoardFilter"><qc-icon name="x" :size="12" /></span></span>
                            </div>
                            <!-- v7.31 (B2): 涨停池表格走 DataTable 契约（统一表头/行高/空态） -->
                            <qc-data-table class="qc-desktop-only" id="ztPoolList" :rows="ztPageRows"
                                           title="涨停池" :empty-text="'当日无涨停'">
                                <el-table-column label="名称" width="90"><template #default="s"><span class="stock-link" @click="openStock(s.row)">{{ s.row.name }}</span></template></el-table-column>
                                    <el-table-column prop="ts_code" label="代码" width="85"></el-table-column>
                                    <el-table-column prop="boards" label="连板" width="55" align="center"></el-table-column>
                                    <el-table-column label="涨停原因" min-width="180"><template #default="s">{{ s.row.reason || '—' }}</template></el-table-column>
                                    <el-table-column prop="pct_chg" label="涨跌幅" width="80" align="right"><template #default="s"><span :class="riseFall(s.row.pct_chg)">{{ fmtPct(s.row.pct_chg) }}</span></template></el-table-column>
                                    <el-table-column prop="first_seal_time" label="首封" width="80"></el-table-column>
                                    <el-table-column prop="break_times" label="炸板" width="55" align="center"></el-table-column>
                                    <el-table-column label="封单" width="90" align="right"><template #default="s">{{ fmtAmount(s.row.seal_amount) }}</template></el-table-column>
                                    <el-table-column prop="industry" label="行业"></el-table-column>
                                    <el-table-column prop="board" label="板别" width="85"></el-table-column>
                            </qc-data-table>
                            <!-- v7.18 (FR-901): 窄屏卡片降级 —— 10 列压进 390px 时窄列仅 3~6px, 不可读 -->
                            <qc-card-list class="qc-mobile-only" :items="ztCards" aria-label="涨停池"
                                @select="onCardPick"></qc-card-list>
                            <!-- v7.18 (FR-902): 分页 (50/页) —— 原 189 行一次渲染 -->
                            <el-pagination
                                v-if="filteredZt.length > PAGE_SIZE"
                                class="qc-zt-pager"
                                layout="prev, pager, next, total"
                                :total="filteredZt.length"
                                :page-size="PAGE_SIZE"
                                :current-page="ztPage"
                                small
                                @current-change="gotoTzPage"></el-pagination>

                            <div class="text-base-secondary mt-8 mb-2">炸板池 ({{ pools.zb ? pools.zb.length : 0 }})</div>
                            <div class="table-container qc-desktop-only">
                                <el-table :data="pools.zb || []" size="small">
                                    <el-table-column label="名称" width="90"><template #default="s"><span class="stock-link" @click="openStock(s.row)">{{ s.row.name }}</span></template></el-table-column>
                                    <el-table-column prop="ts_code" label="代码" width="85"></el-table-column>
                                    <el-table-column prop="pct_chg" label="涨跌幅" width="80" align="right"><template #default="s"><span :class="riseFall(s.row.pct_chg)">{{ fmtPct(s.row.pct_chg) }}</span></template></el-table-column>
                                    <el-table-column prop="break_times" label="炸板" width="55" align="center"></el-table-column>
                                    <el-table-column prop="first_seal_time" label="首封" width="80"></el-table-column>
                                    <el-table-column prop="industry" label="行业"></el-table-column>
                                </el-table>
                            </div>
                            <qc-card-list class="qc-mobile-only" :items="zbCards" aria-label="炸板池"
                                @select="onCardPick"></qc-card-list>

                            <div class="text-base-secondary mt-8 mb-2">跌停池 ({{ pools.dt ? pools.dt.length : 0 }})</div>
                            <div class="table-container qc-desktop-only">
                                <el-table :data="pools.dt || []" size="small">
                                    <el-table-column label="名称" width="90"><template #default="s"><span class="stock-link" @click="openStock(s.row)">{{ s.row.name }}</span></template></el-table-column>
                                    <el-table-column prop="ts_code" label="代码" width="85"></el-table-column>
                                    <el-table-column prop="pct_chg" label="涨跌幅" width="80" align="right"><template #default="s"><span :class="riseFall(s.row.pct_chg)">{{ fmtPct(s.row.pct_chg) }}</span></template></el-table-column>
                                    <el-table-column prop="consec_dt" label="连续跌停" width="80" align="center"></el-table-column>
                                    <el-table-column prop="industry" label="行业"></el-table-column>
                                </el-table>
                            </div>
                            <qc-card-list class="qc-mobile-only" :items="dtCards" aria-label="跌停池"
                                @select="onCardPick"></qc-card-list>
                        </div>
                    </div>

                    <!-- 龙虎榜 -->
                    <div v-if="currentSubPage === 'lhb'" class="card">
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作区 -->
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <el-date-picker v-model="shortDate" type="date" value-format="YYYY-MM-DD" size="small" placeholder="选择交易日" @change="loadLhb"></el-date-picker>
                                <el-button size="small" aria-label="刷新数据" @click="refreshCurrent"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="lhbLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="lhbError" type="error" :title="lhbErrTitle" :desc="lhbErrDesc" @retry="loadLhb"></qc-state-panel>
                        <div v-else-if="lhbRows">
                            <!-- V6.5 (PRD-6.5 F2): 数据源降级提示(非静默空表) -->
                            <div v-if="lhbReason" class="text-xs-tertiary mb-4" title="点击展开完整原因" style="cursor:help"><qc-icon name="alert-triangle" :size="14" /> {{ lhbReason.length > 120 ? lhbReason.slice(0, 120) + '…' : lhbReason }}</div>
                            <div class="flex-wrap mb-4">
                                <qc-stat-card icon="bar-chart-3" :value="lhbRows.length" label="上榜家数"></qc-stat-card>
                                <qc-stat-card icon="landmark" :value="fmtAmount(lhbInstitutionNetBuy)" label="机构净买合计"></qc-stat-card>
                                <qc-stat-card icon="flame" :value="lhbHotMoneyCount" label="游资上榜"></qc-stat-card>
                            </div>
                            <div class="table-container">
                                <el-table :data="lhbPageRows" size="small" max-height="560">
                                    <el-table-column label="名称" width="90" fixed><template #default="s"><span class="stock-link" @click="openStock(s.row)">{{ s.row.name }}</span></template></el-table-column>
                                    <el-table-column prop="ts_code" label="代码" width="85"></el-table-column>
                                    <el-table-column prop="pct_chg" label="涨跌幅" width="85" align="right" sortable><template #default="s"><span :class="riseFall(s.row.pct_chg)">{{ fmtPct(s.row.pct_chg) }}</span></template></el-table-column>
                                    <el-table-column label="净买额" width="105" align="right" sortable sort-by="net_buy"><template #default="s"><span :class="riseFall(s.row.net_buy)">{{ fmtAmount(s.row.net_buy) }}</span></template></el-table-column>
                                    <el-table-column label="买入额" width="100" align="right"><template #default="s">{{ fmtAmount(s.row.buy_amount) }}</template></el-table-column>
                                    <el-table-column label="卖出额" width="100" align="right"><template #default="s">{{ fmtAmount(s.row.sell_amount) }}</template></el-table-column>
                                    <el-table-column label="资金性质" width="130"><template #default="s"><span v-for="(g, i) in (s.row.tags || [])" :key="i" class="tag-chip mr-4" :class="tagClass(g)">{{ g }}</span><span v-if="!(s.row.tags && s.row.tags.length)" class="text-xs-tertiary">—</span></template></el-table-column>
                                    <el-table-column prop="reason" label="上榜原因" min-width="200" show-overflow-tooltip></el-table-column>
                                </el-table>
                                <el-pagination v-if="lhbRows && lhbRows.length > 200" small layout="prev, pager, next, total" :total="lhbRows.length" :page-size="PAGE_SIZE" v-model:current-page="lhbPage" class="mt-4"></el-pagination>
                            </div>
                        </div>
                        <qc-state-panel v-else type="empty" :title="t('common.emptyTitle')" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                    </div>

                    <!-- 板块资金 (V5.2.1: 行业/概念资金流, 今日/5日/10日窗口) -->
                    <div v-if="currentSubPage === 'sector'" class="card">
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作区 -->
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <el-select v-model="sectorType" size="small" class="w-select" @change="loadSectorFlow">
                                    <el-option label="行业资金流" value="行业资金流"></el-option>
                                    <el-option label="概念资金流" value="概念资金流"></el-option>
                                </el-select>
                                <el-select v-model="sectorIndicator" size="small" class="w-select-xs" @change="loadSectorFlow">
                                    <el-option label="今日" value="今日"></el-option>
                                    <el-option label="5日" value="5日"></el-option>
                                    <el-option label="10日" value="10日"></el-option>
                                </el-select>
                                <el-input v-model="sectorKeyword" size="small" placeholder="搜索板块..." clearable style="width:130px"></el-input>
                                <el-button size="small" aria-label="刷新数据" @click="refreshCurrent"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="sectorLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="sectorError" type="error" :title="sectorErrTitle" :desc="sectorErrDesc" @retry="loadSectorFlow"></qc-state-panel>
                        <div v-else-if="sectorRows && sectorRows.length">
                            <div class="flex-wrap mb-4">
                                <qc-stat-card icon="trophy" :value="sectorTopName" label="净流入榜首"></qc-stat-card>
                                <qc-stat-card icon="layers" :value="sectorRows.length" label="板块数"></qc-stat-card>
                                <qc-stat-card icon="wallet" :value="fmtAmount(sectorTopInflow)" label="Top 净流入"></qc-stat-card>
                            </div>
                            <div class="table-container">
                                <el-table :data="sectorPageRows" size="small" max-height="560">
                                    <el-table-column prop="name" label="板块" min-width="120" fixed></el-table-column>
                                    <el-table-column prop="pct_chg" label="涨跌幅" width="95" align="right" sortable><template #default="s"><span :class="riseFall(s.row.pct_chg)">{{ fmtPct(s.row.pct_chg) }}</span></template></el-table-column>
                                    <el-table-column label="主力净流入" width="130" align="right" sortable sort-by="main_net_inflow"><template #default="s"><span :class="riseFall(s.row.main_net_inflow)">{{ fmtAmount(s.row.main_net_inflow) }}</span></template></el-table-column>
                                    <el-table-column label="主力净占比" width="105" align="right"><template #default="s">{{ fmtPct(s.row.main_net_inflow_ratio) }}</template></el-table-column>
                                </el-table>
                                <el-pagination v-if="filteredSectorRows.length > 200" small layout="prev, pager, next, total" :total="filteredSectorRows.length" :page-size="PAGE_SIZE" v-model:current-page="sectorPage" class="mt-4"></el-pagination>
                            </div>
                            <!-- v7.19 (FR-5): 快照态显式标注 —— 数据源断供时不再冒充「服务器错误」 -->
                            <div v-if="sectorStale" class="qc711-note mb-4">
                                <qc-icon name="alert-triangle" :size="12" /> 数据源暂不可用，当前展示截至 {{ sectorStale }} 的快照（非实时）。
                            </div>
                            <div class="text-xs-tertiary mt-4">数据源: {{ sectorSource }} · 实时值口径: 盘中为实时快照, 历史场次仅最近一次抓取值</div>
                        </div>
                        <qc-state-panel v-else type="empty" :title="t('common.emptyTitle')" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                    </div>

                    <!-- 盘中核验 (V5.2.2: 6 时点快照) -->
                    <div v-if="currentSubPage === 'intraday'" class="card">
                        <!-- V6.1 (PRD-6.1 F3): 移除页内标题, 保留操作区 -->
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <el-date-picker v-model="shortDate" type="date" value-format="YYYY-MM-DD" size="small" placeholder="选择交易日" @change="loadIntraday"></el-date-picker>
                                <el-button size="small" type="primary" :loading="intradayCollecting" @click="collectSnapshot">采集当前快照</el-button>
                                <el-button size="small" aria-label="刷新数据" @click="refreshCurrent"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <div class="text-xs-tertiary mb-4">快照仅在交易时段 6 个时点前后 8 分钟可采集 · 历史日绝不现抓</div>
                        <div class="intraday-timeline mb-4">
                            <div v-for="t in intradaySlots" :key="t" class="intraday-slot" :class="slotClass(t)">
                                <span class="intraday-dot"></span>{{ t }}
                            </div>
                        </div>
                        <div class="text-xs-tertiary mb-4">{{ intradayStatus }}</div>
                        <div v-if="intradayMsg" class="mb-4 text-xs-tertiary">{{ intradayMsg }}</div>
                        <qc-state-panel v-if="intradayLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="intradayError" type="error" :title="t('state.intradayError')" :desc="t('state.descNetworkOrService')" @retry="loadIntraday"></qc-state-panel>
                        <div v-else-if="intradaySnapshots && intradaySnapshots.length">
                            <div class="table-container">
                                <el-table :data="intradaySnapshots" size="small">
                                    <el-table-column prop="slot" label="时点" width="90"></el-table-column>
                                    <el-table-column prop="zt_count" label="涨停" width="80" align="right"></el-table-column>
                                    <el-table-column prop="zb_count" label="炸板" width="80" align="right"></el-table-column>
                                    <el-table-column prop="dt_count" label="跌停" width="80" align="right"></el-table-column>
                                    <el-table-column label="炸板率" width="90" align="right"><template #default="s">{{ fmtPct(s.row.broken_rate) }}</template></el-table-column>
                                    <el-table-column label="口径" min-width="140"><template #default="s">{{ s.row.note }}</template></el-table-column>
                                </el-table>
                            </div>
                        </div>
                        <qc-state-panel v-else type="empty" :title="t('common.emptyTitle')" action-text="刷新数据" action-key="refresh"></qc-state-panel>
                    </div>

                    <!-- v7.3.0: 回测与审计（PIT 审计结论 + 样本内外回测 + 财务分位入口） -->
                    <div v-if="currentSubPage === 'overview'" class="card lab-card">
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <span class="card-title">回测与审计</span>
                                <span class="text-xs-tertiary" v-if="lab && lab.audit">PIT 审计：{{ lab.audit.passed ? '通过' : '未通过' }}（{{ lab.audit.total }} 项，失败 {{ lab.audit.failed }}）</span>
                            </div>
                            <div class="flex-c-gap-12">
                                <el-button size="small" aria-label="刷新回测与审计" @click="loadLab(true)"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="labLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="labError" type="empty" :title="t('common.emptyTitle')"
                            :desc="labReason" action-text="重试" @action="loadLab(true)"></qc-state-panel>
                        <div v-else class="lab-grid">
                            <div v-for="blk in labBlocks" :key="blk.title" class="lab-col">
                                <div class="lab-col-title">{{ blk.title }}</div>
                                <div v-for="it in blk.items" :key="it.k" class="pulse-kv">
                                    <span class="pulse-token">{{ it.k }}</span>
                                    <b class="num-tabular">{{ it.v }}</b>
                                </div>
                                <div class="text-xs-tertiary" v-if="blk.hint">{{ blk.hint }}</div>
                            </div>
                        </div>
                    </div>

                    <!-- v7.2.0: 情绪脉冲屏（四组指标由 pulseGroups 计算, 模板保持精简） -->
                    <div v-if="currentSubPage === 'overview'" class="card pulse-card">
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <span class="card-title">情绪脉冲</span>
                                <span class="text-xs-tertiary" v-if="pulse && pulse.sentiment">{{ pulse.sentiment.date }} · 口径 {{ (pulse.sentiment.include_st ? '含 ST' : '不含 ST') }}</span>
                            </div>
                            <div class="flex-c-gap-12">
                                <el-button size="small" aria-label="刷新情绪脉冲" @click="loadPulse(true)"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="pulseLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="pulseError" type="empty" :title="t('common.emptyTitle')"
                            :desc="pulseReason" action-text="重试" @action="loadPulse(true)"></qc-state-panel>
                        <div v-else class="pulse-grid">
                            <div v-for="g in pulseGroups" :key="g.title" class="pulse-col">
                                <div class="pulse-col-title">{{ g.title }}</div>
                                <div v-for="it in g.items" :key="it.k" class="pulse-kv">
                                    <span class="pulse-token">{{ it.k }}</span>
                                    <b class="num-tabular" :class="it.cls">{{ it.v }}</b>
                                </div>
                                <div class="text-xs-tertiary" v-if="g.hint">{{ g.hint }}</div>
                            </div>
                        </div>
                    </div>

                    <!-- v7.1.0: 行业强度作战矩阵（相对强度/加速度/成交额脉冲/排名变化） -->
                    <div v-if="currentSubPage === 'overview'" class="card industry-card">
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <span class="card-title">行业强度</span>
                                <span class="text-xs-tertiary" v-if="industry">覆盖 {{ industry.covered }}/{{ industry.requested }} 行业 · {{ industry.generated_at }}<template v-if="industryStale">（缓存）</template></span>
                            </div>
                            <div class="flex-c-gap-12">
                                <a class="industry-export-link" href="/api/research/industry-export" target="_blank" rel="noopener noreferrer">导出离线报告</a>
                                <el-button size="small" aria-label="刷新行业强度" @click="loadIndustryStrength(true)"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="industryLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="industryError" type="empty"
                            :title="t('common.emptyTitle')" :desc="industryReason"
                            action-text="重试" @action="loadIndustryStrength(true)"></qc-state-panel>
                        <div v-else class="table-container">
                            <el-table :data="industryVisibleRows" size="small" max-height="360">
                                <el-table-column prop="name" label="行业" min-width="120"></el-table-column>
                                <el-table-column label="相对强度(20日)" width="140" align="right"><template #default="s"><span class="num-tabular" :class="riseFall((s.row.rel || {}).rel_20)">{{ fmtPct((s.row.rel || {}).rel_20) }}</span></template></el-table-column>
                                <el-table-column label="加速度" width="110" align="right"><template #default="s">{{ fmtPct(s.row.acceleration) }}</template></el-table-column>
                                <el-table-column label="成交额脉冲" width="110" align="right"><template #default="s">{{ s.row.volume_pulse == null ? '—' : s.row.volume_pulse }}</template></el-table-column>
                                <el-table-column label="排名" width="80" align="right"><template #default="s">{{ s.row.rank_20 == null ? '—' : s.row.rank_20 }}</template></el-table-column>
                                <el-table-column label="排名变化" width="100" align="right"><template #default="s">{{ s.row.rank_change == null ? '—' : s.row.rank_change }}</template></el-table-column>
                            </el-table>
                            <!-- v7.36 (R3 / PERF): 默认 20 行, 其余按需展开 -->
                            <div class="flex-center mt-2" v-if="industry && industry.rows && industry.rows.length > 20">
                                <el-button size="small" text @click="industryShowAll = !industryShowAll">
                                    {{ industryShowAll ? '收起，只看前 20' : '展开全部 ' + industry.rows.length + ' 行' }}
                                </el-button>
                            </div>
                            <div class="text-xs-tertiary mt-2" v-if="industry && industry.meta">口径：{{ industry.meta.caliber }}；{{ industry.meta.disclaimer }}</div>
                        </div>
                    </div>

                    <!-- v6.9.0: 盘中情绪（集合竞价 + 热榜 + 异动解读） -->
                    <div v-if="currentSubPage === 'overview'" class="card sentiment-card">
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <span class="card-title">盘中情绪</span>
                                <span class="text-xs-tertiary">{{ sentimentCaliber }}</span>
                            </div>
                            <div class="flex-c-gap-12">
                                <el-button size="small" aria-label="刷新盘中情绪" @click="loadSentiment(true)"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="sentimentLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="sentimentError" type="empty"
                            :title="t('common.emptyTitle')" :desc="sentimentReason"
                            action-text="重试" @action="loadSentiment(true)"></qc-state-panel>
                        <div v-else class="sentiment-grid">
                            <div class="sentiment-col">
                                <div class="sentiment-col-title">集合竞价 · 短线风向标</div>
                                <div v-if="!sentiment.benchmark || !sentiment.benchmark.count" class="text-xs-tertiary">非竞价时段或无数据</div>
                                <div v-for="b in (sentiment.benchmark && sentiment.benchmark.rows) || []" :key="b.thscode" class="sentiment-row">
                                    <span class="sentiment-name">{{ b.name }}</span>
                                    <span class="num-tabular" :class="riseFall(b.auction_pct)">{{ fmtPct(b.auction_pct) }}</span>
                                </div>
                            </div>
                            <div class="sentiment-col">
                                <div class="sentiment-col-title">{{ (sentiment.hot && sentiment.hot.period_label) || '热榜' }}</div>
                                <div v-if="!sentiment.hot || !sentiment.hot.count" class="text-xs-tertiary">暂无榜单</div>
                                <div v-for="h in (sentiment.hot && sentiment.hot.rows) || []" :key="h.thscode" class="sentiment-row">
                                    <span class="sentiment-rank">{{ h.rank }}</span>
                                    <span class="sentiment-name">{{ h.name }}</span>
                                    <span class="text-xs-tertiary">{{ h.heat }}</span>
                                </div>
                            </div>
                            <div class="sentiment-col">
                                <div class="sentiment-col-title">异动解读</div>
                                <div v-if="!sentiment.anomaly || !sentiment.anomaly.count" class="text-xs-tertiary">当日暂无披露</div>
                                <div v-for="a in (sentiment.anomaly && sentiment.anomaly.rows) || []" :key="a.thscode + (a.tag_name || '')" class="sentiment-row sentiment-anomaly">
                                    <span class="sentiment-name">{{ a.stock_name || a.thscode }}</span>
                                    <span class="sentiment-tag">{{ a.tag_name }}</span>
                                    <div class="sentiment-content">{{ (a.analysis_content || '').slice(0, 80) }}</div>
                                </div>
                                <div v-if="sentiment.anomaly && sentiment.anomaly.disclaimer" class="text-xs-tertiary sentiment-disclaimer">{{ sentiment.anomaly.disclaimer }}</div>
                            </div>
                        </div>
                    </div>

                    <!-- v6.9.0: 事件流（公告/快讯 → 标题 + 摘要 + 原文跳转） -->
                    <div v-if="currentSubPage === 'overview'" class="card events-card">
                        <div class="qc-page-tools">
                            <div class="flex-c-gap-12">
                                <span class="card-title">事件流</span>
                                <span class="text-xs-tertiary">来源 {{ eventsSource }}</span>
                            </div>
                            <div class="flex-c-gap-12">
                                <el-button size="small" aria-label="刷新事件流" @click="loadEventsFlash(true)"><qc-icon name="refresh" :size="14" /></el-button>
                            </div>
                        </div>
                        <qc-state-panel v-if="eventsLoading" type="loading"></qc-state-panel>
                        <qc-state-panel v-else-if="eventsError" type="empty"
                            :title="t('common.emptyTitle')" :desc="eventsReason"
                            action-text="重试" @action="loadEventsFlash(true)"></qc-state-panel>
                        <div v-else>
                            <div v-for="e in eventsRows" :key="e.id" class="event-row">
                                <span class="event-date">{{ e.date }}</span>
                                <span class="event-title">{{ e.title }}</span>
                                <a v-if="e.url" class="event-link" :href="e.url" target="_blank" rel="noopener noreferrer">原文 ↗</a>
                            </div>
                            <div v-if="!eventsRows.length" class="text-xs-tertiary">暂无可展示事件（公告源未接入或当日无更新）</div>
                        </div>
                    </div>
                </div>`;window.__quantModules=window.__quantModules||{};window.__quantModules.shorttermPage=window.__quantModules.shorttermPage||{};window.__quantModules.shorttermPage.view=window.__quantModules.shorttermPage.part1+window.__quantModules.shorttermPage.part2;(function(){const{inject:Z,ref:l,onMounted:E,computed:n,nextTick:p}=Vue;window.__quantComponents=window.__quantComponents||{},window.__quantComponents.ShorttermPage={name:"qc-shortterm-page",template:window.__quantModules.shorttermPage.view,setup(){const h=Z("qcState");if(!h)return{};const _=h.currentPage,R=h.currentSubPage,m=l(""),b=l(null),V=l(!1),q=l(!1),M=l("数据加载失败"),C=l("请检查服务后重试"),S=l(null),L=l(null),u=l(!1),g=l(!1),z=l("数据加载失败"),D=l("请检查服务后重试"),N=l(null),F=l(1),P=50,j=n(function(){const e=L.value||[];if(e.length<=200)return e;const t=(F.value-1)*P;return e.slice(t,t+P)}),I=l(!1),K=n(function(){const e=Te.value&&Te.value.rows||[];return I.value?e:e.slice(0,20)}),v=l(null),Q=l(!1),H=l(!1),B=l(!1),U=l("数据加载失败"),J=l("请检查服务后重试"),W=l([]),w=l(!1);async function X(e){w.value=!0;try{const t=await O("/api/shortterm/dates/summary",!!e);t&&t.success&&(W.value=t.dates||[])}catch{W.value=[]}finally{w.value=!1}}function ce(e){e!==m.value&&(m.value=e,re(!0))}const te=l("行业资金流"),f=l("今日"),i=l(""),o=l(null),c=l(1),d=l(!1),k=l(!1),A=l("数据加载失败"),Ce=l("请检查服务后重试"),ue=l(""),Me=l(""),Le=l(""),de=l(null),ve=l(!1),me=l(null),pe=l(!1),ae=l(!1),fe=l(!1),De=l(""),le=l(""),he=l(!1);function se(){const e=localStorage.getItem("quant_token")||"";return e?{Authorization:"Bearer "+e,"Content-Type":"application/json"}:{"Content-Type":"application/json"}}const be=window.__quantModules.shorttermPage.cache.create({authHeaders:se}),O=be.cachedGet,Je=be.cacheSnapshot;let x=0,ne=0,Fe=0;async function we(e){const t=++x;V.value=!0,q.value=!1;try{const a="/api/shortterm/pools"+(m.value?"?date="+m.value:""),s=await O(a,e);if(t!==x)return;s&&s.success?(b.value=s,p(Ge)):s&&s.detail?(q.value=!0,M.value=String(s.detail),C.value="请先登录后再查看"):(q.value=!0,M.value="数据加载失败",C.value="请检查服务后重试")}catch{if(t!==x)return;q.value=!0,M.value="数据加载失败",C.value="请检查服务后重试"}finally{t===x&&(V.value=!1)}}async function ge(e){const t=++x;u.value=!0,g.value=!1;try{const a="/api/shortterm/lhb"+(m.value?"?date="+m.value:""),s=await O(a,e);if(t!==x)return;s&&s.success?(L.value=Array.isArray(s.rows)?s.rows:null,N.value=s.available===!1&&s.reason||null,F.value=1):s&&s.detail?(g.value=!0,z.value=String(s.detail),D.value="请先登录后再查看"):(g.value=!0,z.value="数据加载失败",D.value="请检查服务后重试")}catch{if(t!==x)return;g.value=!0,z.value="数据加载失败",D.value="请检查服务后重试"}finally{t===x&&(u.value=!1)}}const Ke=n(function(){const e=b.value&&b.value.ladder&&b.value.ladder.tiers;return!e||!Object.keys(e).length?"—":Object.keys(e).sort(function(t,a){return t-a}).map(function(t){return t+"板:"+e[t]}).join(" ")}),oe=n(function(){const e=b.value&&b.value.zt||[];return S.value?e.filter(function(t){return t.boards===S.value}):e});function Qe(){S.value=null}const $=l(1),Ae=n(function(){const e=oe.value||[],t=($.value-1)*P;return e.slice(t,t+P)});function We(e){$.value=e;const t=document.getElementById("ztPoolList");t&&t.scrollIntoView({block:"start",behavior:"smooth"})}Vue.watch(oe,function(){const e=Math.max(1,Math.ceil((oe.value||[]).length/P));$.value>e&&($.value=1)});function ye(e,t){return(e||[]).map(function(a,s){var r=[];return t==="zt"?(r.push({label:"连板",value:a.boards!=null?a.boards+" 板":"—"}),r.push({label:"首封",value:a.first_seal_time||"—"}),r.push({label:"炸板",value:a.break_times!=null?a.break_times+" 次":"—"}),r.push({label:"封单",value:_e(a.seal_amount)})):t==="zb"?(r.push({label:"炸板",value:a.break_times!=null?a.break_times+" 次":"—"}),r.push({label:"首封",value:a.first_seal_time||"—"})):r.push({label:"连续跌停",value:a.consec_dt!=null?a.consec_dt+" 天":"—"}),a.industry&&r.push({label:"行业",value:a.industry}),{key:(a.ts_code||"")+"#"+s,row:a,title:a.name||"—",sub:a.ts_code||"",badge:qe(a.pct_chg),badgeClass:Ie(a.pct_chg),lines:r,note:t==="zt"&&a.reason||"",footer:a.board||""}})}const Xe=n(function(){return ye(Ae.value,"zt")}),$e=n(function(){return ye(b.value&&b.value.zb,"zb")}),et=n(function(){return ye(b.value&&b.value.dt,"dt")});function tt(e){e&&e.row&&Ne(e.row)}const at=n(function(){const e=b.value;if(!e)return!1;const t=e.ladder&&e.ladder.tiers?Object.keys(e.ladder.tiers).length:0;return(e.zt||[]).length+(e.zb||[]).length+(e.dt||[]).length+t>0}),lt=n(function(){const e=v.value&&v.value.emotion&&v.value.emotion.money_effect;return!e||!e.available?"—":e.source==="settled"?"定稿记录":e.source==="realtime"?e.partial?"实时(样本不全)":"实时":"—"}),st=n(function(){const e=v.value&&v.value.emotion&&v.value.emotion.promotion&&v.value.emotion.promotion.tiers&&v.value.emotion.promotion.tiers["1进2"];return e?e.rate:null}),nt=n(function(){const e=v.value&&v.value.emotion&&v.value.emotion.sentiment_cycle;return e&&e.available&&e.current_score!=null?e.current_score.toFixed(2):"—"}),ot=n(function(){const e=v.value&&v.value.emotion&&v.value.emotion.sentiment_cycle;return!e||!e.available?"—":(e.trend||"—")+(e.day_n!=null?" · 距低谷"+e.day_n+"天":"")}),rt=n(function(){const e=v.value&&v.value.emotion;if(!e)return"";const t=[];for(const a of["money_effect","promotion","consec_premium","sentiment_cycle"]){const s=e[a];s&&s.available===!1&&s.reason&&t.push(String(s.reason).replace(/^[[^]]*]s*/,""))}return t.join("；")}),it=n(function(){const e=v.value&&v.value.facts;if(!e)return"";const t=[];for(const a of["seal_quality","loss_effect","feedback_matrix","theme_structure"]){const s=e[a];s&&s.available===!1&&s.reason&&t.push(String(s.reason).replace(/^[[^]]*]s*/,""))}return t.join("；")});function ct(e){return e==null||isNaN(e)?"—":(e*100).toFixed(0)+"%"}function ut(e,t){return e==null?"—":(typeof e=="number"?Math.round(e*100)/100:e)+(t||"")}function dt(e){return"tag-chip mr-4"}function Ie(e){return e==null?"":e>0?"is-rise":e<0?"is-fall":""}function vt(e){return e==="机构"?"is-institution":e==="游资"?"is-hotmoney":e==="主力"?"is-main":""}const mt=n(function(){const e=v.value&&v.value.session_status;if(!e)return"—";const t=v.value.date;return t===e.latest_session&&e.settled?"已收盘":t===e.today&&e.is_trade_day&&!e.settled?"⏳ 盘中 · 未收盘":"历史交易日"}),pt=n(function(){const e=v.value&&v.value.session_status;if(!e)return"";const t=v.value.date;return t===e.latest_session&&e.settled?"is-institution":t===e.today&&e.is_trade_day&&!e.settled?"is-main":""});function Ne(e){e&&e.ts_code&&h&&h.showStockDetail&&h.showStockDetail(e.ts_code)}const ft=n(function(){return(L.value||[]).filter(function(e){return(e.tags||[]).indexOf("机构")>=0}).reduce(function(e,t){return e+(t.net_buy||0)},0)}),ht=n(function(){return(L.value||[]).filter(function(e){return(e.tags||[]).indexOf("游资")>=0}).length}),Oe=n(function(){const e=(o.value||[]).filter(function(t){return t.main_net_inflow!=null});return e.length?e.reduce(function(t,a){return t.main_net_inflow>=a.main_net_inflow?t:a}):null}),bt=n(function(){const e=Oe.value;return e?e.name:"—"}),wt=n(function(){const e=Oe.value;return e?e.main_net_inflow:null}),gt=n(function(){return ue.value||"东财"}),Ve=n(function(){const e=(i.value||"").trim(),t=o.value||[];return e?t.filter(function(a){return a.name&&String(a.name).indexOf(e)>=0}):t});function yt(e){i.value=e||"",h&&h.currentSubPage&&(h.currentSubPage.value="sector")}const _t=n(function(){const e=Ve.value;if(e.length<=200)return e;const t=(c.value-1)*P;return e.slice(t,t+P)}),Y=["09:25","09:35","10:00","11:30","14:00","15:00"],qt=n(function(){const e={};return(me.value||[]).forEach(function(t){e[t.slot]=!0}),e});function kt(e){return qt.value[e]?"is-done":e===je.value?"is-current":"is-empty"}const je=n(function(){const e=new Date,t=(e.getHours()<10?"0":"")+e.getHours(),a=(e.getMinutes()<10?"0":"")+e.getMinutes(),s=t+":"+a;for(var r=0;r<Y.length;r++)if(s===Y[r])return Y[r];for(var y=0;y<Y.length-1;y++){var T=Y[y],G=new Date;G.setHours(Number(T.split(":")[0]),Number(T.split(":")[1]),0,0);var ma=new Date(G.getTime()+8*6e4);if(e>=G&&e<=ma)return T}return""}),xt=n(function(){const e=new Date,t=je.value;if(t)return"当前处于快照窗口 "+t+" (前后 8 分钟) — 可采集";const a=e.getHours(),s=e.getMinutes();let r="";for(let y=0;y<Y.length;y++){const T=Y[y].split(":");if(Number(T[0])>a||Number(T[0])===a&&Number(T[1])>s){r=Y[y];break}}return r?"下一快照时点 "+r+" — 非窗口期不可采集":"今日快照时点已全部结束"}),ee=l(""),Be=l("info"),Ye={1:"var(--state-info-solid)",2:"var(--state-success-solid)",3:"var(--state-warning-solid)",high:"var(--state-danger-solid)"};function St(e){const t=Number(e);return t>=4?Ye.high:Ye[t]||"var(--border-light)"}function Ge(){const e=b.value&&b.value.ladder&&b.value.ladder.tiers;if(!e||!Object.keys(e).length)return;const t=window.__quantModules&&window.__quantModules.charts;if(!t||!t.renderSimpleChartTo)return;const a=S.value,s=t.renderSimpleChartTo("shorttermLadderChart",function(){const r=Object.keys(e).sort(function(y,T){return Number(y)-Number(T)});return{grid:{left:8,right:16,top:20,bottom:4,containLabel:!0},tooltip:{trigger:"axis"},xAxis:{type:"category",data:r.map(function(y){return y+"板"})},yAxis:{type:"value",minInterval:1},series:[{type:"bar",barWidth:"45%",label:{show:!0,position:"top"},data:r.map(function(y){const T=e[y],G=a&&Number(y)===a;return{value:T,itemStyle:{color:T?St(y):"var(--border-light)",opacity:G?1:.55}}})}]}},{key:"shortterm-ladder"});s&&s.off&&(s.off("click"),s.on("click",function(r){if(!r||!r.name)return;const y=parseInt(r.name,10);isNaN(y)||(S.value=S.value===y?null:y)}))}window.__quantModules&&window.__quantModules.echartsTheme&&window.__quantModules.echartsTheme.registerChart&&window.__quantModules.echartsTheme.registerChart(Ge);function _e(e){if(e==null)return"—";const t=Math.abs(e)<.5?0:e,a=Math.abs(t);return a>=1e8?(t/1e8).toFixed(2)+"亿":a>=1e4?(t/1e4).toFixed(0)+"万":t.toFixed(0)}function qe(e){return e==null?"—":(e>=0?"+":"")+e.toFixed(2)+"%"}async function re(e){const t=++ne;H.value=!0,B.value=!1;try{const a="/api/shortterm/overview"+(m.value?"?date="+m.value:""),s=await O(a,e);if(t!==ne)return;s&&s.success?v.value=s:s&&s.detail?(B.value=!0,U.value=String(s.detail),J.value="请先登录后再查看"):(B.value=!0,U.value="数据加载失败",J.value="请检查服务后重试")}catch{if(t!==ne)return;B.value=!0,U.value="数据加载失败",J.value="请检查服务后重试"}finally{t===ne&&(H.value=!1)}}function Pt(e){return new Promise(function(t){setTimeout(t,e)})}async function Tt(e){const t="/api/shortterm/sector-flow?indicator="+encodeURIComponent(f.value)+"&sector_type="+encodeURIComponent(te.value),a=await O(t,e);if(a&&a.success&&a.available)return{ok:!0,res:a};const s=a&&a.error_code||"",r=a&&a.reason?String(a.reason).replace(/^\[[^\]]*\]\s*/,""):"",y=a&&Array.isArray(a.tried)&&a.tried.length?"（尝试："+a.tried.slice(0,3).join("；")+"）":"";if(s==="data_unavailable")return{ok:!1,title:"数据源暂不可用",desc:(r||"东财 / 同花顺行情接口均未返回数据")+y+"。这不是服务端故障：可稍后重试，或到「系统状态」查看数据源健康度。"};if(s==="server_error")return{ok:!1,title:"服务端处理异常",desc:(r||"接口内部异常")+"。请稍后重试；若持续出现请联系管理员。"};if(s==="timeout")return{ok:!1,title:"数据请求超时",desc:"行情接口响应超时，请稍后重试。"};let T="板块资金暂不可用",G="接口未返回数据，请稍后重试";return r?G=r:a&&a.detail&&(T="需要登录后查看",G=String(a.detail)),{ok:!1,title:T,desc:G}}async function ke(e){const t=++x;d.value=!0,k.value=!1;let a=null;for(let s=0;s<2;s+=1){try{const r=await Tt(s>0?!0:e);if(t!==x)return;if(r.ok){o.value=r.res.rows||[],ue.value=r.res.source||(r.res.note?"同花顺":"东财"),Me.value=r.res.error_code||"",Le.value=r.res.error_code==="stale"?String(r.res.captured_at||""):"",c.value=1,k.value=!1,d.value=!1;return}a=r}catch(r){if(t!==x)return;a={ok:!1,title:"数据加载失败",desc:"网络或服务异常："+(r&&r.message?r.message:"未知错误")}}s===0&&await Pt(300)}t===x&&(k.value=!0,A.value=a.title,Ce.value=a.desc,d.value=!1)}async function xe(e){const t=++Fe;try{const a="/api/shortterm/review"+(m.value?"?date="+m.value:""),s=await O(a,e);if(t!==Fe)return;s&&s.success&&(de.value=s.review||null)}catch{}}async function zt(){ve.value=!0;try{const e="/api/shortterm/review"+(m.value?"?date="+m.value:""),t=await fetch(e,{method:"POST",headers:se()}).then(function(a){return a.json()});t&&t.success&&(de.value=t,be.put(e,t),X(!0))}catch{}finally{ve.value=!1}}async function Et(){const e=De.value.trim();if(e){he.value=!0,le.value="";try{const a=await fetch("/api/shortterm/review/chat",{method:"POST",headers:se(),body:JSON.stringify({date:overviewDate.value,question:e})}).then(function(s){return s.json()});le.value=a.answer||"[无回复]"}catch{le.value="[发送失败]"}finally{he.value=!1}}}async function ie(e){const t=++x;pe.value=!0,ae.value=!1;try{const a="/api/shortterm/intraday"+(m.value?"?date="+m.value:""),s=await O(a,e);if(t!==x)return;s&&s.success?me.value=s.snapshots||[]:ae.value=!0}catch{t===x&&(ae.value=!0)}finally{t===x&&(pe.value=!1)}}async function Rt(){fe.value=!0;try{const e="/api/shortterm/intraday/snapshot"+(m.value?"?date="+m.value:""),t=await fetch(e,{method:"POST",headers:se()}).then(function(a){return a.json()});t&&t.success?(t.accepted?(ee.value="已采集 "+t.slot+" 快照"+(t.pools_available&&!t.pools_available.zt?" (池源部分不可用)":""),Be.value="ok"):(ee.value="⏱ "+(t.reason||"非快照时点"),Be.value="warn"),ie()):ee.value="采集失败, 请稍后重试"}catch{ee.value="采集失败, 请稍后重试"}finally{fe.value=!1}}function Ct(){return O("/api/shortterm/latest-session",!1).then(function(e){e&&e.date&&(m.value||(m.value=e.date))}).catch(function(){})}function He(){const e=R.value;e==="ztpool"?we():e==="lhb"?ge():e==="overview"?(re(),xe(),Se(),Pe(),ze(),Ee(),Re()):e==="sector"?ke():e==="intraday"&&ie()}function Mt(){const e=m.value?"?date="+m.value:"";["/api/shortterm/overview"+e,"/api/shortterm/pools"+e,"/api/shortterm/lhb"+e].forEach(function(a){O(a,!1).catch(function(){})})}function Lt(){const e=R.value;e==="ztpool"?we(!0):e==="lhb"?ge(!0):e==="overview"?(re(!0),xe(!0),Se(!0),Pe(!0),ze(!0),Ee(!0),Re(!0)):e==="sector"?ke(!0):e==="intraday"&&ie(!0)}const Ze=window.__quantModules.shorttermPage.tour.create({ref:l,computed:n,currentSubPage:R}),{shorttermTourVisible:Dt,shorttermTourState:Ft,shorttermTourStep:At,shorttermTourProg:It,shorttermTourIsLast:Nt}=Ze,{maybeShowShorttermTour:Ue,shorttermTourNext:Ot,shorttermTourFinish:Vt,shorttermTourSkip:jt}=Ze;E(function(){Ct(),He(),Mt(),Ue(),X()}),Vue.watch(function(){return R.value},function(e){He(),e==="overview"&&Ue()});const Bt=window.__quantModules.shorttermPage.sentiment.create({ref:l,computed:n,cachedGet:O,fmtAmount:_e,fmtPct:qe}),{sentiment:Yt,sentimentLoading:Gt,sentimentError:Ht,sentimentReason:Zt,sentimentCaliber:Ut,eventsRows:Jt,eventsLoading:Kt,eventsError:Qt,eventsReason:Wt,eventsSource:Xt,loadSentiment:Se,loadEventsFlash:Pe,industry:Te,industryLoading:$t,industryError:ea,industryReason:ta,industryStale:aa,loadIndustryStrength:ze,pulse:la,pulseLoading:sa,pulseError:na,pulseReason:oa,pulseGroups:ra,loadPulse:Ee,lab:ia,labLoading:ca,labError:ua,labReason:da,labBlocks:va,loadLab:Re}=Bt;return{currentPage:_,currentSubPage:R,shortDate:m,showAllConditions:Q,pools:b,poolLoading:V,poolError:q,ztBoardFilter:S,filteredZt:oe,clearBoardFilter:Qe,hasAnyPool:at,ztPage:$,ztPageRows:Ae,gotoTzPage:We,ztCards:Xe,zbCards:$e,dtCards:et,onCardPick:tt,poolErrTitle:M,poolErrDesc:C,lhbErrTitle:z,lhbErrDesc:D,overviewErrTitle:U,overviewErrDesc:J,sectorErrTitle:A,sectorErrDesc:Ce,sectorErrorCode:Me,sectorStale:Le,lhbRows:L,lhbLoading:u,lhbError:g,lhbReason:N,lhbPageRows:j,lhbPage:F,overview:v,overviewLoading:H,overviewError:B,dateList:W,dateListLoading:w,loadDateList:X,pickDate:ce,sectorType:te,sectorIndicator:f,sectorKeyword:i,sectorRows:o,filteredSectorRows:Ve,sectorPageRows:_t,sectorPage:c,sectorLoading:d,sectorError:k,sectorFlowSource:ue,PAGE_SIZE:P,gotoSector:yt,review:de,reviewRunning:ve,intradaySnapshots:me,intradayLoading:pe,intradayError:ae,intradayCollecting:fe,intradaySlots:Y,intradayMsg:ee,slotClass:kt,intradayStatus:xt,chatQuestion:De,chatAnswer:le,chatLoading:he,sentiment:Yt,sentimentLoading:Gt,sentimentError:Ht,sentimentReason:Zt,sentimentCaliber:Ut,eventsRows:Jt,eventsLoading:Kt,eventsError:Qt,eventsReason:Wt,eventsSource:Xt,loadSentiment:Se,loadEventsFlash:Pe,industry:Te,industryLoading:$t,industryError:ea,industryReason:ta,industryStale:aa,loadIndustryStrength:ze,industryShowAll:I,industryVisibleRows:K,pulse:la,pulseLoading:sa,pulseError:na,pulseReason:oa,pulseGroups:ra,loadPulse:Ee,lab:ia,labLoading:ca,labError:ua,labReason:da,labBlocks:va,loadLab:Re,loadPools:we,loadLhb:ge,loadOverview:re,loadSectorFlow:ke,loadReview:xe,runReview:zt,sendChat:Et,loadIntraday:ie,collectSnapshot:Rt,refreshCurrent:Lt,ladderText:Ke,fmtAmount:_e,fmtPct:qe,riseFall:Ie,tagClass:vt,openStock:Ne,cacheSnapshot:Je,lhbInstitutionNetBuy:ft,lhbHotMoneyCount:ht,sectorTopName:bt,sectorTopInflow:wt,sectorSource:gt,moneySource:lt,promotion1to2:st,cycleScore:nt,cycleTrend:ot,pct:ct,fmtCond:ut,verdictClass:dt,sessionStatusText:mt,sessionStatusClass:pt,t:h.t,emotionNotice:rt,factsNotice:it,shorttermTourVisible:Dt,shorttermTourState:Ft,shorttermTourStep:At,shorttermTourProg:It,shorttermTourIsLast:Nt,shorttermTourNext:Ot,shorttermTourFinish:Vt,shorttermTourSkip:jt}}}})();
