/* ═══════════ 霞客经纬 · 舆图（游线渲染器） ═══════════
   52 篇游程折线（分色可开关，gx/kr/ws 三源） · 日锚点 · 悬停详情 · 点击开程
   当前阅读锚点朱点高亮 */

const XKMAP = (() => {
  let map, tileLayer = null, tileMode = "physical", tileErrs = 0;
  const lineLayer = L.layerGroup();
  const dotLayer = L.layerGroup();
  const curLayer = L.layerGroup();      // 当前游程高亮 + 阅读锚
  const hidden = new Set();             // 已隐藏游程 id
  let selId = null;
  let curDayIdx = -1;
  let onSelect = null;
  let onDayClick = null;

  function init() {
    if (map) return;                      // 幂等：断言页手动装配与 app 启动各调一次，二次即抛「Map container is already initialized」
    map = L.map("map", {
      attributionControl: false, zoomControl: true,
      center: [27.5, 113.5], zoom: 5,
      maxBounds: XXK_CONF.bounds, maxBoundsViscosity: .6,
    });
    setBasemap("physical");
    lineLayer.addTo(map);
    dotLayer.addTo(map);
    curLayer.addTo(map);
  }

  function setBasemap(mode) {
    if (tileLayer) map.removeLayer(tileLayer);
    tileMode = mode; tileErrs = 0;
    const conf = BASEMAPS[mode];
    tileLayer = L.tileLayer(conf.url, { maxZoom: conf.maxZoom, maxNativeZoom: conf.maxNative }).addTo(map);
    tileLayer.on("tileerror", () => {
      if (++tileErrs > 6 && tileMode !== "physical") setBasemap("physical");  // 瓦片兜底
    });
  }

  /* ── 游程折线 ─────────────────────────────────────── */
  function render() {
    lineLayer.clearLayers(); dotLayer.clearLayers();
    XXK.trips.forEach(t => {
      if (hidden.has(t.id) || !t.path || t.path.length < 2) return;
      const sel = t.id === selId;
      const line = L.polyline(t.path, {
        className: "tripline", smoothFactor: 0,
        color: sel ? "#b23a2e" : t.color,
        weight: sel ? 5 : 3.2,
        opacity: sel ? 1 : .78,
        dashArray: t.stats.days > 40 ? null : null,
      });
      line.on("click", () => { select(t.id, { fly: false }); onSelect && onSelect(t); });
      line.bindTooltip(
        `${t.title} · ${t.year} · ${t.stats.days} 日 · ${t.stats.km.toLocaleString()} km`,
        { direction: "top", opacity: .95, className: "ftip" });
      line.addTo(lineLayer);
      // 起点·终点
      const head = t.path[0], tail = t.path[t.path.length - 1];
      L.circleMarker(head, {
        radius: 4.5, color: "#f6f3e6", weight: 1.5, fillColor: sel ? "#b23a2e" : t.color, fillOpacity: 1,
      }).bindTooltip(`${t.title} · 起点`, { direction: "top" }).addTo(lineLayer);
      L.circleMarker(tail, {
        radius: 3.2, color: "#f6f3e6", weight: 1.2, fillColor: "#8e2b22", fillOpacity: .95,
      }).bindTooltip(`${t.title} · 末锚`, { direction: "top" }).addTo(lineLayer);
    });
  }

  /* 面板遮挡下的可视留白（旗舰站 viewInsets 同构——建站时未抄全，此前点目标一律按整窗居中：
     面板开着时目标挤在可视地图区右侧，离面板左缘只有百余像素）。
     open：true = 随后必开面板（本站点飞行无不如此——reader.open / showDetail 皆先取景后给 #panel 加 .open）。
     面板按布局盒量（offsetLeft / offsetTop），不受滑入动画进度影响。
     基础留白实测：页签 0–50 + 检索框 52–85 → 顶栏取 92（与面板 top:92 同口径）；底栏 44 → 50；余量同梦华。
     窄屏面板若在底部成抽屉（布局盒上缘落在容器下段）→ 让下；否则是右侧卷宗 → 让右。面板横跨整幅时无可让之位，不让。 */
  function viewInsets(open) {
    const sz = map.getSize(), ins = { l: 24, t: 92, r: 12, b: 50 };
    const rr = document.getElementById("rail"), pn = document.getElementById("panel");
    const tg = document.getElementById("railtoggle");
    /* 手机抽屉态（「纲目」按钮显示着）：本站取景都传 open:true——面板随后必开，抽屉随即收起、按钮隐去，左栏不必让位。
       不能量矩形：屏外的左栏宽度照旧 >0，滑动途中还量到半截 */
    if (tg && getComputedStyle(tg).display !== "none") { /* 不让 */ }
    else if (rr && rr.getBoundingClientRect().width > 0) ins.l = Math.max(ins.l, rr.getBoundingClientRect().right + 24);
    /* 显示与否看 getClientRects（display:none 即 0）——fixed 定位的元素 offsetParent 恒为 null，拿它判断会把面板整段跳过 */
    if (pn && pn.getClientRects().length && (open === true || pn.classList.contains("open"))){
      /* 抽屉还是卷宗看布局盒上缘：抽屉贴底（上缘落在容器下段），卷宗自顶栏下沿起。不能问计算样式 top 是否为 auto——
         定位元素的 top 解析值是用值（像素），抽屉也返回 "248px" */
      if (pn.offsetTop > sz.y * .25) ins.b = Math.max(ins.b, sz.y - pn.offsetTop + 12);
      else ins.r = Math.max(ins.r, sz.x - pn.offsetLeft + 12);
    }
    /* 留白不按比例收（旗舰的 .58/.6 收缩在这里反而不利）：窗口越窄，收剩的偏移越把目标推向面板边线、把取景挤到面板底下
       （梦华实测：1100 宽落点偏离带正中 47px；390 手机全屏卷宗下落点 x=95，正中应为 201）。只在面板横跨整幅（窄屏全屏卷宗，左右无可让之位）或竖跨整幅时不让——
       关掉面板后目标仍在正中 */
    if (ins.l + ins.r >= sz.x) ins.r = 12;
    if (ins.t + ins.b >= sz.y) ins.b = 50;
    return ins;
  }

  /* 点目标飞行：视心 = 目标 + (r−l)/2, (b−t)/2，目标即落在未被遮挡区的中心。
     按飞行收尾的那一级投影（旗舰 safeFlyTo 同口径）：动画态 flyTo 收尾不经 _limitZoom、不吸附缩放，传入级数原样生效；
     仅 animate:false / 无 3D 变换（flyTo 转交 setView、会吸附）才按吸附后的级别投影 */
  function flyFocus(pos, zoom, opts) {
    const i = viewInsets(true), any3d = L.Browser.any3d, snap = any3d ? map.options.zoomSnap : 1;
    const z = (any3d && !(opts && opts.animate === false)) || !snap ? zoom
      : Math.max(map.getMinZoom(), Math.min(map.getMaxZoom(), Math.round(zoom / snap) * snap));
    const p = map.project(pos, z);
    p.x += (i.r - i.l) / 2; p.y += (i.b - i.t) / 2;
    map.flyTo(map.unproject(p, z), zoom, opts);
  }

  /* ── 选中游程：锚点层 + 视角 ─────────────────────── */
  function select(id, opt = {}) {
    selId = id;
    render();
    const t = XXK.trips.find(x => x.id === id);
    if (t && t.path.length > 1 && opt.fly !== false) {
      /* 聚焦让位：取景随后必开面板（reader.open / showDetail 皆先 select 后开面板），整条游线让进未被遮挡区 */
      const i = viewInsets(true);
      /* 开程时（reader.open：select 之后同一拍内 gotoDay → markDay 发日飞行）取景不动画。fitBounds 的动画是 CSS 缩放，
         下一帧才启动，markDay 的 map.stop() 停不掉它——半截并入日飞行；取景差 ≤1 级才走动画，差更大本就是瞬时跳转，
         所以短游程才有此弊。即时取景无动画可打断：首帧即日飞行的起点，这一跳用户看不到；
         日飞行「至少取到整程一级」的口径（max(取景级, 7)）不变。首日无锚点则没有日飞行，照旧动画取景 */
      const d0 = opt.day != null ? t.days[opt.day] : null;
      map.fitBounds(L.latLngBounds(t.path).pad(.25), {
        animate: !(d0 && d0.anchor), duration: 1.1,
        paddingTopLeft: [i.l, i.t], paddingBottomRight: [i.r, i.b],
      });
    }
    renderDots(t);
    if (opt.day != null) markDay(t, opt.day, false);
  }

  function renderDots(t) {
    curLayer.clearLayers();
    if (!t) return;
    t.days.forEach((d, i) => {
      if (!d.anchor) return;
      const dot = L.circleMarker(d.anchor.pos, {
        radius: d.jump ? 5.5 : 4,
        color: "#f6f3e6", weight: 1.4, fillColor: "#24495a", fillOpacity: 1,
      });
      const dt = d.y && d.m && d.d ? `${d.y}年${d.m}月${d.d}日` : (d.h || "");
      dot.bindTooltip(
        `${dt} · ${d.anchor.name}${d.anchor.conf === "推" ? "（推）" : ""}${d.jump ? " ⚠跳段" : ""}`,
        { direction: "top", opacity: .95 });
      dot.on("click", () => onDayClick && onDayClick(t, i));
      dot.addTo(curLayer);
    });
  }

  /* 阅读高亮：当前日锚朱点大标 */
  function markDay(t, i, fly = true) {
    curDayIdx = i;
    curLayer.eachLayer(() => {});   // no-op 保持层引用
    renderDots(t);
    const d = t.days[i];
    if (d && d.anchor) {
      L.circleMarker(d.anchor.pos, {
        radius: 8, color: "#b23a2e", weight: 3, fillColor: "#b23a2e", fillOpacity: .35,
      }).bindTooltip(`◈ ${d.h} · ${d.anchor.name}`, { direction: "top" }).addTo(curLayer);
      /* 先停在途动画（fitBounds/flyTo 竞态会使 Leaflet 内部投影 NaN 抛
         "Invalid LatLng object"——书签「回到」与开程并发触发即中）；
         后台标签 Chromium 暂不布局 → 容器 0 尺寸 → project 除零 NaN，
         故加尺寸守卫（0 尺寸跳过飞行，回前台后随日导航再飞） */
      if (fly && map.getSize().x > 0) {
        map.stop();
        flyFocus(d.anchor.pos, Math.max(map.getZoom(), 7), { duration: 1.0 });
      }
    }
  }

  function toggleTrip(id) {
    if (hidden.has(id)) hidden.delete(id);
    else hidden.add(id);
    render();
    return !hidden.has(id);
  }

  function flyTo(pos, zoom = 8) {
    flyFocus(pos, zoom, { duration: 1.0 });
  }

  return {
    init, render, select, markDay, toggleTrip, flyTo, setBasemap,
    get map() { return map; },
    set onSelect(fn) { onSelect = fn; },
    set onDayClick(fn) { onDayClick = fn; },
    get selected() { return selId; },
    get hidden() { return hidden; },
    get curDay() { return curDayIdx; },
  };
})();
window.XKMAP = XKMAP;
