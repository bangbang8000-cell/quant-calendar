// v7.29: 研究任务客户端 — 提交/轮询/取消 (策略回测 / 参数扫描 / 因子研究 / 自定义回测)
// 背景: 研究重接口改为「任务队列 + 独立子进程」后, 前端不再同步等待长请求,
// 而是提交 job 后轮询进度 —— 页面在计算期间保持可交互 (不再整页卡顿)。
(function () {
  window.__quantModules = window.__quantModules || {};
  var BASE = '/api/strategies/research-tasks';

  function authHeaders() {
    var t = localStorage.getItem('quant_token') || '';
    var h = { 'Content-Type': 'application/json' };
    if (t) h['Authorization'] = 'Bearer ' + t;
    return h;
  }

  function submit(kind, payload) {
    return fetch(BASE, {
      method: 'POST', headers: authHeaders(),
      body: JSON.stringify(Object.assign({ kind: kind }, payload || {})),
    }).then(function (r) {
      return r.json().catch(function () { return {}; }).then(function (data) {
        if (!r.ok || !data.job_id) throw new Error(data.detail || '提交研究任务失败');
        return data.job_id;
      });
    });
  }

  function status(jobId) {
    return fetch(BASE + '/' + encodeURIComponent(jobId), { headers: authHeaders() })
      .then(function (r) {
        return r.json().catch(function () { return {}; }).then(function (data) {
          if (!r.ok) throw new Error(data.detail || '查询任务失败');
          return data;
        });
      });
  }

  function cancel(jobId) {
    return fetch(BASE + '/' + encodeURIComponent(jobId) + '/cancel', {
      method: 'POST', headers: authHeaders(),
    }).catch(function () { /* 取消失败不阻塞界面 */ });
  }

  // wait: 轮询到终态 → { ok, data, error, cancelled }
  function wait(jobId, onProgress, intervalMs) {
    var iv = intervalMs || 600;
    function tick() {
      return status(jobId).then(function (s) {
        if (typeof onProgress === 'function') onProgress(Number(s.progress) || 0, s.message || '');
        if (s.status === 'success') return { ok: true, data: s.result, summary: s.summary, status: s };
        if (s.status === 'failed') return { ok: false, error: s.error || '研究任务失败', status: s };
        if (s.status === 'cancelled') return { ok: false, cancelled: true, error: '已取消', status: s };
        return new Promise(function (resolve) { setTimeout(resolve, iv); }).then(tick);
      });
    }
    return tick();
  }

  // run: 提交 + 等待终态, 失败抛错 (err.cancelled 区分用户取消)
  function run(kind, payload, onProgress) {
    return submit(kind, payload).then(function (jobId) {
      return wait(jobId, onProgress).then(function (out) {
        if (!out.ok) {
          var err = new Error(out.error || '研究任务失败');
          err.cancelled = !!out.cancelled;
          throw err;
        }
        return out.data;
      });
    });
  }

  window.__quantModules.researchJobs = {
    submit: submit, status: status, wait: wait, cancel: cancel, run: run,
  };
})();
