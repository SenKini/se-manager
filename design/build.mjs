
import { readFileSync, writeFileSync } from 'node:fs';

const css = readFileSync(new URL('./styles.css', import.meta.url), 'utf8');

const icons = {
  download: '<path d="M12 4v9m0 0 3.2-3.2M12 13 8.8 9.8M5 17v3h14v-3"/>',
  upload: '<path d="M12 16V5m0 0 3.4 3.4M12 5 8.6 8.4M5 17v3h14v-3"/>',
  plus: '<path d="M12 5v14M5 12h14"/>',
  search: '<circle cx="11" cy="11" r="6.2"/><path d="m16 16 3.6 3.6"/>',
  caret: '<path d="m7 10 5 5 5-5"/>',
  calendar: '<rect x="3.5" y="5.5" width="17" height="15" rx="2"/><path d="M3.5 10.5h17M8 3.5v4M16 3.5v4"/>',
  list: '<path d="M4 7h16M4 12h16M4 17h11"/>',
  grid: '<rect x="4" y="4" width="7" height="7" rx="1"/><rect x="13" y="4" width="7" height="7" rx="1"/><rect x="4" y="13" width="7" height="7" rx="1"/><rect x="13" y="13" width="7" height="7" rx="1"/>',
  dots: '<circle cx="5" cy="12" r="1.3" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.3" fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.3" fill="currentColor" stroke="none"/>',
  close: '<path d="m6 6 12 12M18 6 6 18"/>',
  check: '<path d="m5 12.6 4.4 4.4L19 7.4"/>',
  copy: '<rect x="9" y="9" width="11" height="11" rx="1.6"/><path d="M15 6.6V5.6A1.6 1.6 0 0 0 13.4 4H5.6A1.6 1.6 0 0 0 4 5.6v7.8A1.6 1.6 0 0 0 5.6 15h.9"/>',
  info: '<circle cx="12" cy="12" r="8.4"/><path d="M12 11.2v5M12 7.9v.5"/>',
  alert: '<path d="M12 4.4 21 19.6H3L12 4.4Z"/><path d="M12 10v4.2M12 17v.4"/>',
  trash: '<path d="M4.5 7h15M9 7V4.6h6V7M6.6 7l.9 12.4h9l.9-12.4"/>',
  file: '<path d="M6.5 3.5h7l4 4v13h-11v-17Z"/><path d="M13.5 3.5v4h4"/>',
  folder: '<path d="M3.5 6.5h6l1.8 2h9.2v11h-17v-13Z"/>',
  left: '<path d="m14 6-6 6 6 6"/>',
  right: '<path d="m10 6 6 6-6 6"/>',
  open: '<path d="M14 4h6v6"/><path d="M20 4 11 13"/><path d="M18 15.5V20H4V6h5"/>',
  archive: '<path d="M3 7h18M5.5 7v12.5h13V7M9.5 11.5h5"/>',
  layers: '<path d="M12 3.6 20.5 8 12 12.4 3.5 8 12 3.6Zm8.5 7.9L12 15.9 3.5 11.5M20.5 15.4 12 19.8l-8.5-4.4"/>',
  user: '<circle cx="12" cy="8" r="3.5"/><path d="M5 20c.7-3.4 3.6-5.2 7-5.2s6.3 1.8 7 5.2"/>',
  scale: '<path d="M12 4v16M6.5 7.5h11M8.5 7.5 6 13.5h5L8.5 7.5Zm7 0L13 13.5h5l-2.5-6Z"/>',
  book: '<path d="M4 5.5h6.5v13H4v-13Zm9.5 0H20v13h-6.5v-13Z"/>',
  sliders: '<path d="M4 8h9m3 0h4M4 16h3m3 0h10"/><circle cx="15" cy="8" r="2"/><circle cx="9" cy="16" r="2"/>',
  log: '<path d="M6 3.5h8l4 4v13H6V3.5ZM9 9h6M9 13h6M9 17h4"/>'
};

const ic = (n, cls) => '<svg class="' + (cls || 'ico') + '" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round">' + icons[n] + '</svg>';

const NAVS = [
  ['归档', 'archive'],
  ['资源', 'layers', 1],
  ['下载记录', 'download'],
  ['作者', 'user'],
  ['目录配置', 'folder'],
  ['对账', 'scale'],
  ['字典管理', 'book'],
  ['字段管理', 'sliders'],
  ['日志', 'log']
];

const ROWS = [
  { code: 'ANIME_000087', title: '潮声 Echoes of the Tide', alias: '潮のこえ / Echoes of the Tide', type: '动画', cls: 'd-anime', ch: '潮', author: '三重野', date: '2025-11-04', cor: '修正', ccls: 'c-ok' },
  { code: 'COMIC_000412', title: '盐与月', alias: 'Salt & Moon', type: '漫画', cls: 'd-comic', ch: '盐', author: '早雾', date: '2026-02-18', cor: '无修正', ccls: 'c-none' },
  { code: 'DOUJIN_000233', title: '第五号温室', alias: 'Greenhouse No.5', type: '同人', cls: 'd-doujin', ch: '温', author: '白井悠', date: '2025-08-30', cor: '无修正', ccls: 'c-none' },
  { code: 'GAME_000041', title: 'Long Way Home', alias: '归途', type: '游戏', cls: 'd-game', ch: 'L', author: 'KOU', date: '2024-12-02', cor: '修正', ccls: 'c-ok' },
  { code: 'AV_000156', title: '初雪 First Snow', alias: 'はつゆき', type: 'AV', cls: 'd-av', ch: '初', author: '—', date: '2025-01-22', cor: '无修正', ccls: 'c-none' },
  { code: 'COMIC_000411', title: '夜行图书馆', alias: 'Night Library', type: '漫画', cls: 'd-comic', ch: '夜', author: '早雾', date: '2026-01-09', cor: '补丁修正', ccls: 'c-patch' },
  { code: 'ANIME_000086', title: '银河邮差', alias: 'Galactic Post', type: '动画', cls: 'd-anime', ch: '银', author: '三重野', date: '2025-06-21', cor: '修正', ccls: 'c-ok' },
  { code: 'COMIC_000410', title: '二十四节气绘卷', alias: '节气绘卷', type: '漫画', cls: 'd-comic', ch: '节', author: '三日月', date: '2025-03-14', cor: '无修正', ccls: 'c-none' },
  { code: 'DOUJIN_000232', title: '夏日残响', alias: 'Summer Reverb', type: '同人', cls: 'd-doujin', ch: '夏', author: '白井悠', date: '2024-07-19', cor: '无修正', ccls: 'c-none' },
  { code: 'ANIME_000085', title: '苔与光', alias: 'Moss & Light', type: '动画', cls: 'd-anime', ch: '苔', author: 'KOU', date: '2024-04-05', cor: '修正', ccls: 'c-ok' },
  { code: 'COMIC_000409', title: '夏天结束时', alias: 'When Summer Ends', type: '漫画', cls: 'd-comic', ch: '夏', author: '三日月', date: '2024-01-12', cor: '无修正', ccls: 'c-none' },
  { code: 'COMIC_000408', title: '雨的资料室', alias: 'Archive of Rain', type: '漫画', cls: 'd-comic', ch: '雨', author: '三日月', date: '2023-11-08', cor: '无修正', ccls: 'c-none' }
];

const PALS = [
  ['#C08A5E', '#8C5732'], ['#8FA6A0', '#4E7269'], ['#B3A068', '#856A2F'],
  ['#9B90B2', '#685C88'], ['#C29C88', '#96654F'], ['#8CA3B8', '#52708B'],
  ['#B79A8B', '#87614B'], ['#A8AF8A', '#737C4B'], ['#BE9FA6', '#8B6270'],
  ['#92A8A3', '#587874'], ['#BDAA84', '#8B7243'], ['#9FA9B0', '#66757E']
];

const MOTIFS = [
  p => '<circle cx="150" cy="142" r="92" fill="none" stroke="#FBF5E7" stroke-opacity=".26"/>' +
       '<path d="M34 334h232M34 356h232M34 378h150" stroke="#FBF5E7" stroke-opacity=".18"/>',
  p => '<path d="M0 116h300M0 252h300" stroke="#FBF5E7" stroke-opacity=".18"/>' +
       '<path d="M214 0v400" stroke="#FBF5E7" stroke-opacity=".13"/>',
  p => '<circle cx="238" cy="72" r="56" fill="none" stroke="#FBF5E7" stroke-opacity=".2"/>' +
       '<path d="M0 400 300 96" stroke="#FBF5E7" stroke-opacity=".14"/>'
];

function cover(i, ch) {
  const p = PALS[i % PALS.length];
  const id = 'g' + i;
  return '<svg class="art" viewBox="0 0 300 400" preserveAspectRatio="xMidYMid slice" aria-hidden="true">' +
    '<defs><linearGradient id="' + id + '" x1="0" y1="0" x2="1" y2="1">' +
    '<stop offset="0" stop-color="' + p[0] + '"/><stop offset="1" stop-color="' + p[1] + '"/></linearGradient></defs>' +
    '<rect width="300" height="400" fill="url(#' + id + ')"/>' +
    MOTIFS[i % MOTIFS.length](p) +
    '<text x="150" y="214" text-anchor="middle" font-family="Noto Serif SC, serif" font-size="106" fill="#FBF5E7" fill-opacity=".9">' + ch + '</text>' +
    '</svg>';
}

const chk = on => '<span class="chk' + (on ? ' on' : '') + '">' + (on ? ic('check') : '') + '</span>';

const rail = (active) => {
  const cur = active || '资源';
  return '<aside class="rail">' +
    '<div class="brand"><span class="mark">库</span><div><b>资源管理器</b><small>本地单机 · SQLite</small></div></div>' +
    '<nav class="nav">' + NAVS.map(n =>
      '<a class="nv' + (n[0] === cur ? ' on' : '') + '">' + ic(n[1]) + '<span>' + n[0] + '</span></a>').join('') +
    '</nav>' +
  '</aside>';
};

const topbarOf = (title, subHtml, actsHtml) =>
  '<header class="top">' +
    '<div class="titles"><h1>' + title + '</h1><p class="sub">' + subHtml + '</p></div>' +
    '<div class="acts">' + actsHtml + '</div>' +
  '</header>';

const topbar = () => topbarOf('资源',
  '<span>一级资源 <b class="mono">8,412</b> 条</span><i></i><span>二级资源 <b class="mono">21,994</b> 条</span>',
  '<button class="btn">' + ic('upload') + '导入</button>' +
  '<button class="btn">' + ic('download') + '导出</button>' +
  '<button class="btn btn-primary">' + ic('plus') + '新增资源</button>');

const sel = (w, label) => '<div class="sel ' + w + '">' + label + ic('caret', 'caret') + '</div>';

const filterbar = view =>
  '<div class="filters">' +
    '<div class="search">' + ic('search') + '<span>搜索标题、别名或编号</span><kbd class="kbd">Ctrl K</kbd></div>' +
    sel('w-type', '全部类型') + sel('w-auth', '全部作者') + sel('w-corr', '全部修正情况') +
    '<div class="dates">' + ic('calendar') + '<span>2024-01-01</span><span class="arrow">→</span><span>2026-10-24</span></div>' +
    '<button class="reset">重置</button>' +
    '<div class="fright">' +
      sel('w-sort', '按日期排序') +
      '<div class="seg">' +
        '<b class="' + (view === 'list' ? 'on' : '') + '">' + ic('list') + '列表</b>' +
        '<b class="' + (view === 'cards' ? 'on' : '') + '">' + ic('grid') + '卡片</b>' +
      '</div>' +
    '</div>' +
  '</div>';

const batchbar = n =>
  '<div class="batch">' +
    '<span>已选 <b class="cnt">' + n + '</b> 项</span><i class="sep"></i>' +
    '<a class="lnk">全选当前筛选结果（8,412）</a>' +
    '<div class="bacts">' +
      '<button class="btn btn-sm btn-danger">' + ic('trash') + '批量删除</button>' +
      '<button class="btn btn-sm btn-plain">取消选择</button>' +
    '</div>' +
  '</div>';

const listTable = (sels, open) =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:44px"><col style="width:150px"><col><col style="width:96px"><col style="width:120px"><col style="width:100px"><col style="width:110px"><col style="width:120px"></colgroup>' +
    '<thead><tr><th>' + chk(false) + '</th><th>编号</th><th>标题 · 别名</th><th>资源类型</th><th>作者</th><th>修正情况</th><th>日期</th><th>操作</th></tr></thead>' +
    '<tbody>' + ROWS.slice(0, 11).map(r => {
      const on = sels.indexOf(r.code) >= 0;
      return '<tr class="' + (on ? 'picked' : '') + (open === r.code ? ' open' : '') + '">' +
        '<td>' + chk(on) + '</td>' +
        '<td><span class="code">' + r.code + '</span></td>' +
        '<td><div class="cell-title"><span class="thumb">' + cover(ROWS.indexOf(r), r.ch) + '</span>' +
          '<span class="tt"><span class="t1">' + r.title + '</span><span class="t2">' + r.alias + '</span></span></div></td>' +
        '<td><span class="tcell"><i class="dot ' + r.cls + '"></i>' + r.type + '</span></td>' +
        '<td><span class="auth">' + r.author + '</span></td>' +
        '<td><span class="corr"><i class="dot ' + r.ccls + '"></i>' + r.cor + '</span></td>' +
        '<td><span class="dt">' + r.date + '</span></td>' +
        '<td><div class="acts-cell"><a class="lnk">查看</a><a class="lnk">编辑</a><button class="iconbtn">' + ic('dots') + '</button></div></td>' +
        '</tr>';
    }).join('') + '</tbody>' +
  '</table></div>';

const cardsGrid = () =>
  '<div class="cards">' + ROWS.slice(0, 10).map((r, i) =>
    '<article class="card">' +
      '<div class="cover">' + cover(i, r.ch) +
        '<span class="chip-cor">' + r.cor + '</span>' +
      '</div>' +
      '<div class="cbody">' +
        '<div class="crow"><span class="cc">' + r.code + '</span><a class="cl">查看</a><a class="cl">编辑</a></div>' +
        '<h3 class="ctitle">' + r.title + '</h3>' + '<div class="calias">' + r.alias + '</div>' +
        '<div class="cmeta"><i class="dot ' + r.cls + '"></i><span>' + r.type + '</span><i></i><span>' + r.author + '</span><i></i><span class="d">' + r.date + '</span></div>' +
      '</div>' +
    '</article>').join('') + '</div>';

const pager = () =>
  '<footer class="pager">' +
    '<span class="count">显示第 <b class="mono">1–20</b> 条，共 <b class="mono">8,412</b> 条</span>' +
    '<div class="pages">' +
      '<button class="pg nav">' + ic('left') + '</button>' +
      '<button class="pg on">1</button><button class="pg">2</button><button class="pg">3</button><button class="pg">4</button>' +
      '<span class="pg ell">…</span><button class="pg">421</button>' +
      '<button class="pg nav">' + ic('right') + '</button>' +
    '</div>' +
    '<div class="per"><span>每页</span>' + sel('', '20 条') + '</div>' +
  '</footer>';

const SUBS = [
  ['EPISODE_000312', '潮声 EP01', '01'],
  ['EPISODE_000313', '潮声 EP02', '02'],
  ['EPISODE_000314', '潮声 EP03', '03'],
  ['EPISODE_000315', '潮声 EP04', '04']
];

const drawer = () =>
  '<div class="scrim"></div>' +
  '<aside class="drawer">' +
    '<div class="dhead">' +
      '<span class="kicker"><span class="tag">L0</span> 一级资源</span>' +
      '<h2>潮声 Echoes of the Tide</h2>' +
      '<div class="alias">潮のこえ / Echoes of the Tide</div>' +
      '<button class="dclose">' + ic('close') + '</button>' +
    '</div>' +
    '<div class="plate"><span class="pl">编号</span><span class="pcode">ANIME_000087</span>' +
      '<div class="pacts"><button class="iconbtn">' + ic('copy') + '</button></div></div>' +
    '<div class="dbody">' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>基础信息</h4><div class="line"></div>' +
          '<div class="right">' + ic('info') + '动画类型暂无扩展字段<a class="lnk">字段管理</a></div></div>' +
        '<div class="grid2"><div><div class="lab">标题<span class="req">*</span></div><div class="inp">潮声 Echoes of the Tide</div></div>' +
        '<div><div class="lab">别名</div><div class="inp">潮のこえ / Echoes of the Tide</div></div></div>' +
        '<div class="grid4" style="margin-top:10px">' +
          '<div><div class="lab">资源类型</div>' + '<div class="inp sel">动画' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">作者</div><div class="inp sel">三重野' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">修正情况</div><div class="inp sel">修正' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">日期</div><div class="inp mono">' + ic('calendar') + '2025-11-04</div></div>' +
        '</div>' +
        '<div style="margin-top:10px"><div class="lab">备注</div>' +
          '<div class="inp faint">含 12 集，外挂简繁字幕；第 4 集音轨已替换。</div></div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>文件与封面</h4><div class="line"></div>' +
          '<div class="right">文件类型由系统按磁盘形态自动维护</div></div>' +
        '<div class="lab">文件路径</div>' +
        '<div class="row-field"><div class="inp mono"><span class="ell">E:\\Media\\资源库\\ANIME_000087</span></div>' +
          '<button class="btn-xs">' + ic('open') + '打开</button></div>' +
        '<div class="lab" style="margin-top:10px">封面文件</div>' +
        '<div class="row-field"><div class="inp mono"><span class="ell">E:\\Media\\资源库\\ANIME_000087\\cover.jpg</span></div>' +
          '<button class="btn-xs">更换</button></div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>二级资源</h4><span class="cnt">12 条</span><div class="line"></div>' +
          '<button class="btn btn-sm">' + ic('plus') + '新增二级资源</button></div>' +
        '<div class="subtable"><table>' +
          '<colgroup><col style="width:150px"><col><col style="width:72px"><col style="width:104px"></colgroup>' +
          '<thead><tr><th>编号</th><th>标题</th><th class="ta-r">集号</th><th class="ta-r">操作</th></tr></thead>' +
          '<tbody>' + SUBS.map(s =>
            '<tr><td><span class="code">' + s[0] + '</span></td><td>' + s[1] + '</td>' +
            '<td class="mono ta-r">' + s[2] + '</td>' +
            '<td><span class="act"><a class="lnk">查看</a><a class="lnk">编辑</a></span></td></tr>').join('') +
          '</tbody></table></div>' +
        '<div class="subnote"><span>仅展示该一级资源目录内的文件与子目录</span><a class="lnk">展开其余 8 条</a></div>' +
      '</section>' +
    '</div>' +
    '<div class="dfoot"><button class="del">' + ic('trash') + '删除资源</button>' +
      '<div class="rg"><button class="btn">取消</button><button class="btn btn-primary">保存修改</button></div></div>' +
  '</aside>';

const PICKS = [
  ['EP05 潮声.mkv', true],
  ['EP06 潮声.mkv', true],
  ['EP07 潮声.mkv', true]
];

const modalNew = () =>
  '<div class="modal">' +
    '<div class="mhead"><h3>新增二级资源</h3>' +
      '<div class="msub">父资源　潮声 Echoes of the Tide<i></i><span class="mono">ANIME_000087</span></div></div>' +
    '<div class="mbody">' +
      '<div class="lab">选择父资源目录中的文件或子目录</div>' +
      '<div class="picklist">' + PICKS.map((p, i) =>
        '<div class="pick' + (i === 0 ? ' on' : '') + '">' +
          '<span class="radio' + (i === 0 ? ' on' : '') + '"></span>' +
          ic(p[1] ? 'file' : 'folder') +
          '<span class="pname">' + p[0] + '</span>' +
        '</div>').join('') + '</div>' +
      '<div class="inherit">' + ic('info') +
        '<span class="txt">已默认继承上级：资源类型 <b>剧集</b> · 作者 <b>三重野</b> · 日期 <b>2025-11-04</b></span>' +
        '<a class="lnk">逐项可改</a></div>' +
      '<div style="margin-top:12px"><div class="lab">标题<span class="req">*</span></div>' +
        '<div class="inp">潮声 EP05</div></div>' +
      '<div class="grid2" style="margin-top:10px">' +
        '<div><div class="lab">集号<span class="flag">扩展字段</span></div><div class="inp">05</div></div>' +
        '<div><div class="lab">资源类型<span class="flag">继承</span></div><div class="inp sel">剧集' + ic('caret', 'caret') + '</div></div>' +
        '<div><div class="lab">作者<span class="flag">继承</span></div><div class="inp sel">三重野' + ic('caret', 'caret') + '</div></div>' +
        '<div><div class="lab">日期<span class="flag">继承</span></div><div class="inp mono">' + ic('calendar') + '2025-11-04</div></div>' +
      '</div>' +
      '<div class="codestrip"><span>编号</span><span class="pcode">EPISODE_000316</span>' +
        '<span class="note">保存后按前缀分配，删除后不回收</span></div>' +
    '</div>' +
    '<div class="mfoot"><button class="btn">取消</button><button class="btn btn-primary">保存</button></div>' +
  '</div>';

const dialogDelete = () =>
  '<div class="confirm">' +
    '<div class="ch"><h3>删除「潮声 Echoes of the Tide」？</h3>' +
      '<div class="cs"><span class="mono">ANIME_000087</span><i></i>一级资源</div></div>' +
    '<div class="cb">删除后不可恢复。' +
      '<ul><li>该资源下的 12 条二级资源及其扩展字段值会一并删除</li>' +
      '<li>编号 ANIME_000087 不再分配给其他资源</li></ul></div>' +
    '<div class="cf"><button class="btn">取消</button><button class="btn btn-solid-danger">确认删除</button></div>' +
  '</div>';

const toastMissing = () =>
  '<div class="toastwrap"><div class="toast">' +
    '<div class="th">' + ic('alert') + '文件不存在，无法打开<button class="iconbtn x">' + ic('close') + '</button></div>' +
    '<div class="path">E:\\Media\\资源库\\ANIME_000087</div>' +
    '<div class="td">该路径已被移动或删除，可在「对账」中查看文件缺失记录。</div>' +
    '<div class="tf"><button class="btn-xs">' + ic('copy') + '复制路径</button><a class="lnk">去对账查看</a></div>' +
  '</div></div>';

function page(opts) {
  const o = opts || {};
  const view = o.view || 'list';
  const sels = o.sels || [];
  const extra = o.extra || '';
  const body = o.body;
  const main = body
    ? '<main class="main">' + (o.head || topbar()) + (o.toolbar || '') + body + '</main>'
    : '<main class="main">' + topbar() + filterbar(view) +
        (sels.length ? batchbar(sels.length) : '') +
        '<div class="content">' +
          (view === 'list' ? listTable(sels, o.open) : cardsGrid()) +
          pager() +
        '</div>' +
      '</main>';
  return '<!doctype html>\n<html lang="zh-CN"><head><meta charset="utf-8">' +
    '<meta name="viewport" content="width=1440">' +
    '<title>资源管理器 · ' + (o.title || '资源') + '</title><style>' + css + '</style></head><body>' +
    '<div class="app">' + rail(o.nav) + main + '</div>' + extra + '</body></html>';
}


/* ================= 07 归档 · 入口 ================= */
const navSvg = (n) => ic(n);

const secHead = (title, sub, acts) =>
  topbarOf(title, sub, acts);

const archiveEntry = () => {
  const head = topbarOf('归档',
    '<span>待归档 <b class="mono">12</b> 条</span><i></i><span>归档目录 <b class="mono">E:\\Archive</b></span><i></i><span>数据目录 <b class="mono">E:\\Media\\资源库</b></span>',
    '<button class="btn">' + ic('archive') + '归档记录</button>');
  const card = (icon, t, d, stat, btn) =>
    '<div class="srcard">' +
      '<div class="sh">' + ic(icon) + '<h3>' + t + '</h3></div>' +
      '<p class="sd">' + d + '</p>' +
      '<div class="sf"><span class="stat">' + stat + '</span>' + btn + '</div>' +
    '</div>';
  const body =
    '<div class="pane">' +
      '<div class="srcs">' +
        card('download', '从下载记录归档',
          '取下载记录中状态为「已下载」的记录，以记录中填写的已下载路径为依据，每条记录直接作为一条一级资源。',
          '可归档 <b>12</b> 条',
          '<button class="btn btn-primary">' + ic('plus') + '开始归档</button>') +
        card('folder', '从目录扫描归档',
          '先在归档目录中选择子目录作为扫描范围，扫描结果中每个条目作为一条一级资源，再人工确认清单。',
          '归档目录 <b>4</b> 个子目录',
          '<button class="btn">选择扫描范围</button>') +
      '</div>' +
      '<div class="panel grow">' +
        '<div class="panel-h"><h3>可归档的下载记录</h3><span class="cnt">共 12 条 · 显示 5 条</span>' +
          '<div class="r"><button class="btn btn-sm">查看全部 12 条</button></div></div>' +
        '<div class="panel-b flush"><div class="tablewrap"><table>' +
          '<colgroup><col style="width:44px"><col><col style="width:100px"><col style="width:84px"><col style="width:98px"><col style="width:268px"></colgroup>' +
          '<thead><tr><th>' + chk(true) + '</th><th>链接</th><th>作者</th><th>类型</th><th>日期</th><th>已下载路径</th></tr></thead>' +
          '<tbody>' + DLD.filter(d => d.st === '已下载').map(d =>
            '<tr><td>' + chk(true) + '</td>' +
            '<td><span class="mono" style="font-size:11.5px">' + d.url + '</span></td>' +
            '<td><span class="tcell">' + d.author + '</span></td>' +
            '<td><span class="tcell dim">' + d.type + '</span></td>' +
            '<td><span class="dt">' + d.date + '</span></td>' +
            '<td><span class="mono dim" style="font-size:11.5px">' + d.path + '</span></td></tr>').join('') +
          '</tbody></table></div></div>' +
        '<div class="panel-f"><span class="hintline">' + ic('info') + '以已下载路径为依据，每条记录作为一条一级资源；归档成功后记录状态置为「已归档」，与资源不再建立关联</span></div>' +
      '</div>' +
      '<div class="panel">' +
        '<div class="panel-h"><h3>归档规则</h3><span class="cnt">两种来源各自成批，不混批</span></div>' +
        '<div class="panel-b">' +
          '<div class="rules">' +
            '<div class="rule"><span class="k">目标位置</span><span class="v">数据目录主目录 <b class="mono">E:\\Media\\资源库</b>，未配置时禁止归档</span></div>' +
            '<div class="rule"><span class="k">编号分配</span><span class="v">一级与二级各自按类型前缀生成编号，写入父级关系与层级</span></div>' +
            '<div class="rule"><span class="k">文件移动</span><span class="v">以一级为单位整体移动，目录以各自编号命名，扩展名保留</span></div>' +
            '<div class="rule"><span class="k">失败处理</span><span class="v">单条失败整条回滚，来源保持原状态并写入 WARN 日志</span></div>' +
          '</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '归档', title: '归档', head: head, body: body });
};

/* ================= 08 归档 · 目录扫描 ================= */
const scanTree = () =>
  '<div class="tree">' +
    '<div class="tn"><span class="tw">' + ic('caret') + '</span>' + ic('folder') + '<span>E:\\Archive</span></div>' +
    '<div class="tn l2"><span class="tw"></span>' + ic('folder') + '<span>2024春番</span><span class="num">6</span></div>' +
    '<div class="tn l2"><span class="tw"></span>' + ic('folder') + '<span>2024夏番</span><span class="num">4</span></div>' +
    '<div class="tn l2 on"><span class="tw"></span>' + ic('folder') + '<span>2025冬番</span><span class="num">9</span></div>' +
    '<div class="tn l2"><span class="tw"></span>' + ic('folder') + '<span>单部收藏</span><span class="num">2</span></div>' +
    '<div class="tn l2"><span class="tw"></span>' + ic('folder') + '<span>待整理</span><span class="num">17</span></div>' +
  '</div>';

const SCANROWS = [
  ['潮声 Echoes of the Tide', '目录', '1.42 GB', '2025-11-04 21:08'],
  ['盐与月', '目录', '684 MB', '2026-02-18 09:31'],
  ['Long Way Home', '目录', '3.18 GB', '2025-12-02 22:40'],
  ['第五号温室', '目录', '512 MB', '2025-08-30 14:12'],
  ['银河邮差', '目录', '2.05 GB', '2025-06-21 20:05'],
  ['苔与光', '目录', '1.76 GB', '2025-03-14 18:22'],
  ['夜行图书馆', '目录', '940 MB', '2026-01-09 11:47'],
  ['夏日残响', '目录', '628 MB', '2025-07-19 16:33'],
  ['二十四节气绘卷', '目录', '1.10 GB', '2025-03-14 10:02']
];

const archiveScan = () => {
  const head = topbarOf('归档 · 目录扫描',
    '<span>当前扫描范围 <b class="mono">E:\\Archive\\2025冬番</b></span><i></i><span>扫描到 <b class="mono">9</b> 个条目</span>',
    '<button class="btn">取消</button>');
  const steps =
    '<div class="steps">' +
      '<span class="stp on"><b>1</b>选择扫描范围</span><span class="bar"></span>' +
      '<span class="stp"><b>2</b>确认一级清单</span><span class="bar"></span>' +
      '<span class="stp"><b>3</b>逐条编辑并归档</span>' +
    '</div>';
  const body =
    '<div class="pane tight">' + steps +
      '<div class="split">' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>归档目录</h3><span class="cnt">401 主目录</span></div>' +
          '<div class="panel-b flush">' + scanTree() + '</div>' +
          '<div class="panel-f"><span class="hintline">' + ic('info') + '仅可选择子目录作为扫描范围</span></div>' +
        '</div>' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>扫描范围内容</h3><span class="cnt">E:\\Archive\\2025冬番 · 9 个条目</span>' +
            '<div class="r"><button class="btn btn-sm">' + ic('search') + '重新扫描</button></div></div>' +
          '<div class="panel-b flush">' +
            '<div class="tablewrap"><table>' +
              '<colgroup><col style="width:44px"><col><col style="width:92px"><col style="width:104px"><col style="width:150px"></colgroup>' +
              '<thead><tr><th>' + chk(true) + '</th><th>名称</th><th>形态</th><th>大小</th><th>修改时间</th></tr></thead>' +
              '<tbody>' + SCANROWS.map(r =>
                '<tr><td>' + chk(true) + '</td>' +
                '<td><div class="cell-title">' + ic('folder') + '<span class="tt"><span class="t1" style="font-size:12.5px">' + r[0] + '</span></span></div></td>' +
                '<td><span class="tcell dim">' + r[1] + '</span></td>' +
                '<td><span class="dt">' + r[2] + '</span></td>' +
                '<td><span class="dt">' + r[3] + '</span></td></tr>').join('') +
              '</tbody></table></div>' +
          '</div>' +
          '<div class="panel-f">' +
            '<span class="hintline">' + ic('info') + '扫描范围下每个条目将作为一条一级资源</span>' +
            '<div class="rg"><button class="btn">上一步</button><button class="btn btn-primary">下一步 · 确认一级清单</button></div>' +
          '</div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '归档', title: '归档 · 目录扫描', head: head, body: body });
};

/* ================= 09 归档 · 确认一级清单 ================= */
const ARCH_ITEMS = [
  { code: 'ANIME_000087', title: '潮声 Echoes of the Tide', size: '1.42 GB', subs: [
      ['EPISODE_000312', 'EP01.mkv', '1.38 GB', true],
      ['EPISODE_000313', 'EP02.mkv', '1.41 GB', true],
      ['EPISODE_000314', 'EP03.mkv', '1.36 GB', true],
      ['EPISODE_000315', 'EP04.mkv', '1.40 GB', false]
    ], open: true, on: true, type: '动画' },
  { code: 'COMIC_000412', title: '盐与月', size: '684 MB', subs: null, on: true, type: '漫画' },
  { code: 'GAME_000041', title: 'Long Way Home', size: '3.18 GB', subs: null, on: true, type: '游戏' },
  { code: 'DOUJIN_000233', title: '第五号温室', size: '512 MB', subs: [
      ['EPISODE_000320', 'vol.1.zip', '256 MB', true],
      ['EPISODE_000321', 'vol.2.zip', '256 MB', true]
    ], on: true, type: '同人' },
  { code: 'ANIME_000086', title: '银河邮差', size: '2.05 GB', subs: null, on: true, type: '动画' },
  { code: 'ANIME_000085', title: '苔与光', size: '1.76 GB', subs: null, on: false, type: '动画' }
];

const archList = () =>
  '<div class="alist">' + ARCH_ITEMS.map((it) =>
    '<div class="aitem' + (it.on ? ' picked' : '') + '">' +
      '<div class="arow">' +
        chk(it.on) +
        '<span class="acode">' + (it.code || '待分配') + '</span>' +
        '<span class="atitle"><span class="t1">' + it.title + '</span><span class="t2">' + it.size + ' · ' + (it.subs ? it.subs.length + ' 个条目' : '无子条目') + '</span></span>' +
        '<span class="ameta">' + it.type + '</span>' +
        '<span class="asub-n">' + (it.subs ? '二级 ' + it.subs.length + ' 条' : '—') + '</span>' +
        '<span class="ar"><a class="lnk">编辑</a></span>' +
      '</div>' +
    '</div>').join('') + '</div>';

const archiveReview = () => {
  const head = topbarOf('归档 · 确认清单',
    '<span>扫描范围 <b class="mono">E:\\Archive\\2025冬番</b></span><i></i><span>一级 <b class="mono">6</b> 条</span><i></i><span>已勾选 <b class="mono">5</b> 条</span>',
    '<button class="btn">取消</button>');
  const steps =
    '<div class="steps">' +
      '<span class="stp done"><b>1</b>选择扫描范围</span><span class="bar"></span>' +
      '<span class="stp on"><b>2</b>确认一级清单</span><span class="bar"></span>' +
      '<span class="stp"><b>3</b>逐条编辑并归档</span>' +
    '</div>';
  const body =
    '<div class="pane tight">' + steps +
      '<div class="panel grow">' +
        '<div class="panel-h"><h3>一级资源清单</h3><span class="cnt">已选 5 / 6</span>' +
          '<div class="r"><button class="btn btn-sm btn-plain">全选</button><button class="btn btn-sm btn-plain">取消选择</button>' +
          '<button class="btn btn-sm">' + ic('sliders') + '批量填写类型与作者</button></div></div>' +
        '<div class="panel-b flush" style="padding:12px">' + archList() + '</div>' +
        '<div class="panel-f">' +
          '<span class="hintline">' + ic('info') + '取消勾选的一级资源不会归档；二级条目在「编辑」中逐条勾选确认</span>' +
          '<div class="rg"><button class="btn">上一步</button><button class="btn btn-primary">下一步 · 逐条编辑并归档</button></div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '归档', title: '归档 · 确认清单', head: head, body: body });
};

/* ================= 10 归档 · 逐条编辑 ================= */
const archEditDrawer = () =>
  '<div class="scrim"></div>' +
  '<aside class="drawer">' +
    '<div class="dhead">' +
      '<span class="kicker"><span class="tag">L0</span> 归档 · 逐条编辑 2 / 5</span>' +
      '<h2>潮声 Echoes of the Tide</h2>' +
      '<div class="alias">来源 E:\\Archive\\2025冬番\\潮声 Echoes of the Tide</div>' +
      '<button class="dclose">' + ic('close') + '</button>' +
    '</div>' +
    '<div class="plate"><span class="pl">编号</span><span class="pcode">ANIME_000087</span>' +
      '<span class="badge gray" style="margin-left:4px">归档时分配</span>' +
      '<div class="pacts"><a class="lnk">上一条</a><a class="lnk">下一条</a></div></div>' +
    '<div class="dbody">' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>基础信息</h4><div class="line"></div>' +
          '<div class="right">' + ic('info') + '同一张表单用于一级与二级</div></div>' +
        '<div class="grid2"><div><div class="lab">标题<span class="req">*</span></div><div class="inp">潮声 Echoes of the Tide</div></div>' +
        '<div><div class="lab">别名</div><div class="inp">潮のこえ / Echoes of the Tide</div></div></div>' +
        '<div class="grid4" style="margin-top:10px">' +
          '<div><div class="lab">资源类型</div><div class="inp sel">动画' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">作者</div><div class="inp sel">三重野' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">修正情况</div><div class="inp sel">修正' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">日期</div><div class="inp mono">' + ic('calendar') + '2025-11-04</div></div>' +
        '</div>' +
        '<div style="margin-top:10px"><div class="lab">备注</div><div class="inp faint">含 4 集，外挂简繁字幕。</div></div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>扩展字段</h4><span class="cnt">动画 · 3 项</span><div class="line"></div>' +
          '<div class="right"><a class="lnk">字段管理</a></div></div>' +
        '<div class="grid2">' +
          '<div><div class="lab">声优<span class="flag">actor</span></div><div class="inp">水树奈奈、宫野真守</div></div>' +
          '<div><div class="lab">版本<span class="flag">version</span></div><div class="inp">Blu-ray 1080p</div></div>' +
        '</div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>二级资源</h4><span class="cnt">已勾选 3 / 4</span><div class="line"></div>' +
          '<div class="right">' + ic('info') + '二级默认继承类型、作者与日期</div></div>' +
        '<div class="subtable"><table>' +
          '<colgroup><col style="width:36px"><col style="width:146px"><col><col style="width:96px"><col style="width:56px"></colgroup>' +
          '<thead><tr><th>' + chk(true) + '</th><th>编号</th><th>标题</th><th class="ta-r">大小</th><th class="ta-r">操作</th></tr></thead>' +
          '<tbody>' + [
            ['EPISODE_000312', 'EP01.mkv', '1.38 GB', true],
            ['EPISODE_000313', 'EP02.mkv', '1.41 GB', true],
            ['EPISODE_000314', 'EP03.mkv', '1.36 GB', true],
            ['EPISODE_000315', 'EP04.mkv', '1.40 GB', false]
          ].map(s =>
            '<tr><td>' + chk(s[3]) + '</td><td><span class="code">' + s[0] + '</span></td><td class="' + (s[3] ? '' : 'dim') + '">' + s[1] + '</td>' +
            '<td class="mono ta-r dim">' + s[2] + '</td><td><span class="act"><a class="lnk">编辑</a></span></td></tr>').join('') +
          '</tbody></table></div>' +
      '</section>' +
    '</div>' +
    '<div class="dfoot"><span class="hintline">' + ic('info') + '保存后可继续编辑下一条</span>' +
      '<div class="rg"><button class="btn">取消</button><button class="btn btn-primary">保存并继续</button></div></div>' +
  '</aside>';

const archiveEdit = () => {
  const p = archiveReview();
  return p.replace('</body></html>', archEditDrawer() + '</body></html>');
};

/* ================= 11 下载记录 · 列表 ================= */
const DLD = [
  { url: 'https://example.org/post/2024/11/tide-echoes', author: '三重野', type: '动画', cls: 'd-anime', date: '2025-11-02', st: '已归档', s: 's-103', path: 'E:\\Archive\\2025冬番\\潮声' },
  { url: 'https://example.org/post/salt-and-moon', author: '早雾', type: '漫画', cls: 'd-comic', date: '2026-02-16', st: '已下载', s: 's-102', path: 'D:\\Downloads\\盐与月.zip' },
  { url: 'https://example.org/post/greenhouse-05', author: '白井悠', type: '同人', cls: 'd-doujin', date: '2025-08-28', st: '已下载', s: 's-102', path: 'D:\\Downloads\\第五号温室' },
  { url: 'https://example.org/post/long-way-home', author: 'KOU', type: '游戏', cls: 'd-game', date: '2025-11-30', st: '待下载', s: 's-101', path: '—' },
  { url: 'https://example.org/post/first-snow', author: '—', type: 'AV', cls: 'd-av', date: '2025-01-20', st: '已下载', s: 's-102', path: 'D:\\Downloads\\初雪.mp4' },
  { url: 'https://example.org/post/night-library', author: '早雾', type: '漫画', cls: 'd-comic', date: '2026-01-08', st: '待下载', s: 's-101', path: '—' },
  { url: 'https://example.org/post/galactic-post', author: '三重野', type: '动画', cls: 'd-anime', date: '2025-06-19', st: '待下载', s: 's-101', path: '—' },
  { url: 'https://example.org/post/summer-reverb', author: '白井悠', type: '同人', cls: 'd-doujin', date: '2024-07-17', st: '已归档', s: 's-103', path: 'E:\\Archive\\2024夏番\\夏日残响' },
  { url: 'https://example.org/post/moss-and-light', author: 'KOU', type: '动画', cls: 'd-anime', date: '2024-04-02', st: '已下载', s: 's-102', path: 'D:\\Downloads\\Moss & Light' },
  { url: 'https://example.org/post/when-summer-ends', author: '三日月', type: '漫画', cls: 'd-comic', date: '2024-01-10', st: '待下载', s: 's-101', path: '—' },
  { url: 'https://example.org/post/archive-of-rain', author: '三日月', type: '漫画', cls: 'd-comic', date: '2023-11-06', st: '已下载', s: 's-102', path: 'D:\\Downloads\\雨的资料室' }
];

const dlTable = (sels) =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:44px"><col><col style="width:110px"><col style="width:92px"><col style="width:100px"><col style="width:96px"><col style="width:248px"><col style="width:104px"></colgroup>' +
    '<thead><tr><th>' + chk(false) + '</th><th>链接</th><th>作者</th><th>类型</th><th>日期</th><th>状态</th><th>已下载路径</th><th>操作</th></tr></thead>' +
    '<tbody>' + DLD.map(r => {
      const on = sels.indexOf(r.url) >= 0;
      return '<tr class="' + (on ? 'picked' : '') + '">' +
        '<td>' + chk(on) + '</td>' +
        '<td><span class="tt"><span class="t1" style="font-family:var(--mono);font-size:11.5px;color:var(--ink-2);font-weight:400;letter-spacing:0">' + r.url + '</span></span></td>' +
        '<td><span class="auth">' + r.author + '</span></td>' +
        '<td><span class="tcell"><i class="dot ' + r.cls + '"></i>' + r.type + '</span></td>' +
        '<td><span class="dt">' + r.date + '</span></td>' +
        '<td><span class="stt"><i class="dot ' + r.s + '"></i>' + r.st + '</span></td>' +
        '<td><span class="dt dim" style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + r.path + '</span></td>' +
        '<td><div class="acts-cell"><a class="lnk">查看</a><a class="lnk">编辑</a><button class="iconbtn">' + ic('dots') + '</button></div></td></tr>';
    }).join('') + '</tbody></table></div>';

const downloadsList = (sels) => {
  const head = topbarOf('下载记录',
    '<span>共 <b class="mono">428</b> 条</span><i></i><span>待下载 <b class="mono">12</b></span><i></i><span>已下载 <b class="mono">96</b></span><i></i><span>已归档 <b class="mono">320</b></span>',
    '<button class="btn">' + ic('upload') + '导入</button><button class="btn">' + ic('download') + '导出</button>' +
    '<button class="btn btn-primary">' + ic('plus') + '新增记录</button>');
  const filters =
    '<div class="filters">' +
      '<div class="search">' + ic('search') + '<span>搜索链接或作者</span><kbd class="kbd">Ctrl K</kbd></div>' +
      sel('w-type', '全部状态') + sel('w-corr', '全部类型') +
      '<div class="dates">' + ic('calendar') + '<span>2023-01-01</span><span class="arrow">→</span><span>2026-10-24</span></div>' +
      '<button class="reset">重置</button>' +
      '<div class="fright">' + sel('w-sort', '按日期排序') + '</div>' +
    '</div>';
  const n = (sels || []).length;
  const batch = n
    ? '<div class="batch"><span>已选 <b class="cnt">' + n + '</b> 项</span><i class="sep"></i>' +
      '<a class="lnk">全选当前筛选结果（428）</a>' +
      '<div class="bacts">' +
        '<button class="btn btn-sm btn-primary">' + ic('check') + '标记为已下载</button>' +
        '<button class="btn btn-sm btn-danger">' + ic('trash') + '批量删除</button>' +
        '<button class="btn btn-sm btn-plain">取消选择</button>' +
      '</div></div>'
    : '';
  const content = '<div class="content">' + dlTable(sels || []) +
    '<footer class="pager"><span class="count">显示第 <b class="mono">1–20</b> 条，共 <b class="mono">428</b> 条</span>' +
      '<div class="pages"><button class="pg nav">' + ic('left') + '</button><button class="pg on">1</button><button class="pg">2</button><button class="pg">3</button>' +
      '<span class="pg ell">…</span><button class="pg">22</button><button class="pg nav">' + ic('right') + '</button></div>' +
      '<div class="per"><span>每页</span>' + sel('', '20 条') + '</div></footer></div>';
  return page({ nav: '下载记录', title: '下载记录', head: head, body: filters + batch + content });
};


/* ================= 12 下载记录 · 新增 ================= */
const dlDrawer = () =>
  '<div class="scrim"></div>' +
  '<aside class="drawer" style="width:620px">' +
    '<div class="dhead">' +
      '<span class="kicker"><span class="tag">新</span> 下载记录</span>' +
      '<h2>新增下载记录</h2>' +
      '<div class="alias">状态按 待下载 → 已下载 → 已归档 单向推进</div>' +
      '<button class="dclose">' + ic('close') + '</button>' +
    '</div>' +
    '<div class="plate"><span class="pl">状态</span><span class="pcode" style="font-size:12px">待下载</span>' +
      '<span class="badge gray" style="margin-left:2px">新增默认</span></div>' +
    '<div class="dbody">' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>来源信息</h4><div class="line"></div></div>' +
        '<div class="lab">链接<span class="req">*</span></div>' +
        '<div class="inp mono"><span class="ell">https://example.org/post/salt-and-moon</span></div>' +
        '<div class="grid2" style="margin-top:10px">' +
          '<div><div class="lab">作者</div><div class="inp">早雾</div></div>' +
          '<div><div class="lab">类型</div><div class="inp sel">漫画' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">日期</div><div class="inp mono">' + ic('calendar') + '2026-02-16</div></div>' +
          '<div><div class="lab">状态</div><div class="inp sel">待下载' + ic('caret', 'caret') + '</div></div>' +
        '</div>' +
        '<div style="margin-top:10px"><div class="lab">备注</div><div class="inp faint">自购，含特典册扫描。</div></div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>下载与解压</h4><div class="line"></div></div>' +
        '<div class="lab">已下载路径<span class="flag">转为已下载时必填</span></div>' +
        '<div class="inp faint mono"><span class="ell">转为「已下载」时必须填写已存在的绝对路径</span></div>' +
        '<div class="hintline" style="margin-top:6px">' + ic('info') + '保存时会校验路径为绝对路径且磁盘上存在，否则不允许保存。</div>' +
        '<div class="grid2" style="margin-top:10px">' +
          '<div><div class="lab">解压码</div><div class="inp mono faint">—</div></div>' +
          '<div><div class="lab">提取码</div><div class="inp mono faint">—</div></div>' +
        '</div>' +
      '</section>' +
    '</div>' +
    '<div class="dfoot"><span class="hintline">' + ic('info') + '状态只能单向前进，不能回退</span>' +
      '<div class="rg"><button class="btn">取消</button><button class="btn btn-primary">保存</button></div></div>' +
  '</aside>';

const downloadNew = () =>
  downloadsList([]).replace('</body></html>', dlDrawer() + '</body></html>');

/* ================= 13 下载记录 · 批量推进被整批拒绝 ================= */
const dlRejectDialog = () =>
  '<div class="confirm" style="width:604px">' +
    '<div class="ch"><h3>无法批量标记为已下载</h3>' +
      '<div class="cs"><span class="mono">3 项</span><i></i>其中 2 项不符合条件</div></div>' +
    '<div class="cb">' +
      '<div class="banner bad" style="margin-bottom:10px">' + ic('alert') + '<span>批量推进为整批处理：只要批内存在不符合条件的记录，整批都不会被修改。</span></div>' +
      '<div class="subtable"><table>' +
        '<colgroup><col><col style="width:210px"></colgroup>' +
        '<thead><tr><th>记录</th><th>原因</th></tr></thead>' +
        '<tbody>' +
          '<tr><td><span class="code">盐与月</span></td><td class="dim">状态已是「已下载」，不能重复推进</td></tr>' +
          '<tr><td><span class="code">Long Way Home</span></td><td class="dim">未填写已下载路径</td></tr>' +
          '<tr><td><span class="code">夜行图书馆</span></td><td class="dim">已下载路径在磁盘上不存在</td></tr>' +
        '</tbody></table></div>' +
    '</div>' +
    '<div class="cf"><button class="btn">取消</button><button class="btn btn-primary">逐条处理后重试</button></div>' +
  '</div>';

const downloadReject = () =>
  downloadsList(['https://example.org/post/salt-and-moon', 'https://example.org/post/long-way-home', 'https://example.org/post/night-library'])
    .replace('</body></html>', '<div class="overlay">' + dlRejectDialog() + '</div></body></html>');

/* ================= 14 作者 · 列表 ================= */
const AUTHORS = [
  { name: '三重野', types: ['动画', '游戏'], fav: '完全收藏', fcls: 'ok', until: '2026-03-01', note: '主要收录 2019 年后的作品' },
  { name: '早雾', types: ['漫画'], fav: '部分收藏', fcls: 'warn', until: '—', note: '仅收录单行本' },
  { name: '白井悠', types: ['同人', '漫画'], fav: '完全收藏', fcls: 'ok', until: '2025-12-31', note: '—' },
  { name: 'KOU', types: ['游戏', '动画'], fav: '未知', fcls: 'gray', until: '—', note: '独立社团' },
  { name: '三日月', types: ['漫画'], fav: '部分收藏', fcls: 'warn', until: '2026-06-30', note: '长期连载' },
  { name: '霜岛', types: ['AV'], fav: '未知', fcls: 'gray', until: '—', note: '—' },
  { name: '水无月', types: ['同人'], fav: '完全收藏', fcls: 'ok', until: '2026-01-31', note: '—' },
  { name: '薄明', types: ['动画'], fav: '部分收藏', fcls: 'warn', until: '—', note: '剧场版为主' }
];

const auTable = (sels) =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:44px"><col><col style="width:300px"><col style="width:118px"><col style="width:106px"><col><col style="width:104px"></colgroup>' +
    '<thead><tr><th>' + chk(false) + '</th><th>作者名称</th><th>作者类型</th><th>收藏状态</th><th>截至日期</th><th>备注</th><th>操作</th></tr></thead>' +
    '<tbody>' + AUTHORS.map(a => {
      const on = (sels || []).indexOf(a.name) >= 0;
      return '<tr class="' + (on ? 'picked' : '') + '">' +
        '<td>' + chk(on) + '</td>' +
        '<td><span class="tt"><span class="t1">' + a.name + '</span></span></td>' +
        '<td><div class="chips">' + a.types.map(t => '<span class="chip" style="height:22px;font-size:10.5px;padding:0 8px">' + t + '</span>').join('') + '</div></td>' +
        '<td><span class="badge ' + a.fcls + '">' + a.fav + '</span></td>' +
        '<td><span class="dt">' + a.until + '</span></td>' +
        '<td><span class="auth dim">' + a.note + '</span></td>' +
        '<td><div class="acts-cell"><a class="lnk">编辑</a><button class="iconbtn">' + ic('dots') + '</button></div></td></tr>';
    }).join('') + '</tbody></table></div>';

const authorsList = (sels) => {
  const head = topbarOf('作者',
    '<span>共 <b class="mono">128</b> 位</span><i></i><span>完全收藏 <b class="mono">42</b></span><i></i><span>部分收藏 <b class="mono">31</b></span><i></i><span>未知 <b class="mono">55</b></span>',
    '<button class="btn">' + ic('upload') + '导入</button><button class="btn">' + ic('download') + '导出</button>' +
    '<button class="btn btn-primary">' + ic('plus') + '新增作者</button>');
  const filters =
    '<div class="filters">' +
      '<div class="search">' + ic('search') + '<span>搜索作者名称</span><kbd class="kbd">Ctrl K</kbd></div>' +
      sel('w-corr', '全部收藏状态') + sel('w-type', '全部作者类型') +
      '<button class="reset">重置</button>' +
      '<div class="fright">' + sel('w-sort', '按名称排序') + '</div>' +
    '</div>';
  const n = (sels || []).length;
  const batch = n
    ? '<div class="batch"><span>已选 <b class="cnt">' + n + '</b> 项</span><i class="sep"></i>' +
      '<a class="lnk">全选当前筛选结果（128）</a>' +
      '<div class="bacts"><button class="btn btn-sm btn-danger">' + ic('trash') + '批量删除</button>' +
      '<button class="btn btn-sm btn-plain">取消选择</button></div></div>'
    : '';
  const content = '<div class="content">' + auTable(sels) +
    '<footer class="pager"><span class="count">显示第 <b class="mono">1–20</b> 条，共 <b class="mono">128</b> 条</span>' +
      '<div class="pages"><button class="pg nav">' + ic('left') + '</button><button class="pg on">1</button><button class="pg">2</button>' +
      '<span class="pg ell">…</span><button class="pg">7</button><button class="pg nav">' + ic('right') + '</button></div>' +
      '<div class="per"><span>每页</span>' + sel('', '20 条') + '</div></footer></div>';
  return page({ nav: '作者', title: '作者', head: head, body: filters + batch + content });
};

/* ================= 15 作者 · 表单 ================= */
const authorTypes = ['漫画', '同人', '动画', 'AV', '游戏'];
const authorDrawer = () =>
  '<div class="scrim"></div>' +
  '<aside class="drawer" style="width:620px">' +
    '<div class="dhead">' +
      '<span class="kicker"><span class="tag">编辑</span> 作者</span>' +
      '<h2>白井悠</h2>' +
      '<div class="alias">作者类型与资源类型取自同一份字典</div>' +
      '<button class="dclose">' + ic('close') + '</button>' +
    '</div>' +
    '<div class="dbody" style="padding-top:18px">' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>基础信息</h4><div class="line"></div></div>' +
        '<div class="lab">作者名称<span class="req">*</span></div>' +
        '<div class="inp">白井悠</div>' +
        '<div class="grid2" style="margin-top:10px">' +
          '<div><div class="lab">收藏状态</div><div class="inp sel">完全收藏' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">截至日期<span class="flag">仅展示</span></div><div class="inp mono">' + ic('calendar') + '2025-12-31</div></div>' +
        '</div>' +
        '<div class="hintline" style="margin-top:6px">' + ic('info') + '截至日期用于标记收录截止，不参与筛选与校验。</div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>作者类型</h4><span class="cnt">可多选 · 已选 2</span><div class="line"></div></div>' +
        '<div class="chips">' + authorTypes.map(t =>
          '<span class="chip' + (t === '同人' || t === '漫画' ? ' on' : '') + '">' +
          (t === '同人' || t === '漫画' ? ic('check') : '') + t + '</span>').join('') + '</div>' +
        '<div class="hintline" style="margin-top:8px">' + ic('info') + '作者类型取自「资源类型」字典，同一作者同一类型只保存一条。</div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>备注</h4><div class="line"></div></div>' +
        '<div class="inp area" style="height:72px;align-items:flex-start;padding:8px 10px">同人社团，2016 年起活跃；部分作品仅出展贩售。</div>' +
      '</section>' +
    '</div>' +
    '<div class="dfoot"><button class="del">' + ic('trash') + '删除作者</button>' +
      '<div class="rg"><button class="btn">取消</button><button class="btn btn-primary">保存修改</button></div></div>' +
  '</aside>';

const authorForm = () =>
  authorsList([]).replace('</body></html>', authorDrawer() + '</body></html>');

/* ================= 16 作者 · 删除级联确认 ================= */
const authorDeleteDialog = () =>
  '<div class="confirm">' +
    '<div class="ch"><h3>删除作者「白井悠」？</h3>' +
      '<div class="cs"><span class="mono">2 个作者类型</span><i></i>删除后不可恢复</div></div>' +
    '<div class="cb">' +
      '<ul><li>该作者名下的 12 条一级资源及其二级资源、扩展字段值会一并删除</li>' +
      '<li>该作者的 2 条作者类型关联会一并删除</li>' +
      '<li>涉及资源的编号不再分配给其他资源</li></ul>' +
      '<div class="hintline bad" style="margin-top:10px">' + ic('alert') + '此操作不可撤销。</div>' +
    '</div>' +
    '<div class="cf"><button class="btn">取消</button><button class="btn btn-solid-danger">确认删除</button></div>' +
  '</div>';

const authorDelete = () =>
  authorsList(['白井悠']).replace('</body></html>', '<div class="overlay">' + authorDeleteDialog() + '</div></body></html>');


/* ================= 17 目录配置 · 列表 ================= */
const DIRS = [
  ['E:\\Archive', '归档', '主目录'],
  ['E:\\Archive\\2025冬番', '归档', ''],
  ['E:\\Archive\\单部收藏', '归档', ''],
  ['E:\\Media\\资源库', '资源', '主目录'],
  ['E:\\Media\\待整理', '资源', ''],
  ['D:\\Logs', '日志', '主目录'],
  ['E:\\Backup', '备份', '主目录'],
  ['F:\\Backup\\2026', '备份', '']
];

const dirTable = (sels) =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:44px"><col><col style="width:118px"><col style="width:150px"><col style="width:170px"></colgroup>' +
    '<thead><tr><th>' + chk(false) + '</th><th>路径</th><th>目录类型</th><th>主目录</th><th>操作</th></tr></thead>' +
    '<tbody>' + DIRS.map(d => {
      const on = (sels || []).indexOf(d[0]) >= 0;
      const main = d[2] === '主目录';
      return '<tr class="' + (on ? 'picked' : '') + '">' +
        '<td>' + chk(on) + '</td>' +
        '<td><span class="tt"><span class="t1" style="font-family:var(--mono);font-size:12px;font-weight:400;color:var(--ink-2);letter-spacing:.01em">' + d[0] + '</span></span></td>' +
        '<td><span class="tcell">' + d[1] + '</span></td>' +
        '<td>' + (main ? '<span class="badge">主目录</span>' : '<a class="lnk dim">设为主目录</a>') + '</td>' +
        '<td><div class="acts-cell"><a class="lnk">编辑</a><a class="lnk" style="color:var(--clay)">删除</a></div></td></tr>';
    }).join('') + '</tbody></table></div>';

const dirsList = (sels) => {
  const head = topbarOf('目录配置',
    '<span>共 <b class="mono">8</b> 条路径</span><i></i><span>归档 <b class="mono">3</b></span><i></i><span>资源 <b class="mono">2</b></span><i></i><span>日志 <b class="mono">1</b></span><i></i><span>备份 <b class="mono">2</b></span>',
    '<button class="btn btn-primary">' + ic('plus') + '新增目录</button>');
  const filters =
    '<div class="filters">' +
      '<div class="search">' + ic('search') + '<span>搜索路径</span><kbd class="kbd">Ctrl K</kbd></div>' +
      sel('w-type', '全部目录类型') +
      '<span class="hintline" style="margin-left:4px">' + ic('info') + '同一目录类型只允许一个主目录</span>' +
      '<button class="reset">重置</button>' +
      '<div class="fright">' + sel('w-sort', '按类型排序') + '</div>' +
    '</div>';
  const n = (sels || []).length;
  const batch = n
    ? '<div class="batch"><span>已选 <b class="cnt">' + n + '</b> 项</span><i class="sep"></i>' +
      '<span class="dim" style="font-size:11.5px">主目录需先切换为普通目录才能删除</span>' +
      '<div class="bacts"><button class="btn btn-sm btn-danger">' + ic('trash') + '批量删除</button>' +
      '<button class="btn btn-sm btn-plain">取消选择</button></div></div>'
    : '';
  const content = '<div class="content">' + dirTable(sels) +
    '<footer class="pager"><span class="count">显示第 <b class="mono">1–20</b> 条，共 <b class="mono">8</b> 条</span>' +
      '<div class="pages"><button class="pg on">1</button></div>' +
      '<div class="per"><span>每页</span>' + sel('', '20 条') + '</div></footer></div>';
  return page({ nav: '目录配置', title: '目录配置', head: head, body: filters + batch + content });
};

/* ================= 18 目录配置 · 新增（路径校验） ================= */
const dirDrawer = () =>
  '<div class="scrim"></div>' +
  '<aside class="drawer" style="width:620px">' +
    '<div class="dhead">' +
      '<span class="kicker"><span class="tag">新增</span> 目录配置</span>' +
      '<h2>新增目录</h2>' +
      '<div class="alias">保存前会校验路径存在性与可写性</div>' +
      '<button class="dclose">' + ic('close') + '</button>' +
    '</div>' +
    '<div class="dbody" style="padding-top:18px">' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>路径</h4><div class="line"></div></div>' +
        '<div class="lab">目录路径<span class="req">*</span></div>' +
        '<div class="row-field"><div class="inp mono"><span class="ell">E:\\Archive\\2025秋番</span></div>' +
          '<button class="btn-xs">' + ic('folder') + '浏览</button></div>' +
        '<div class="banner bad" style="margin-top:10px">' + ic('alert') +
          '<span>该路径在磁盘上不存在。可点击右侧按钮在当前位置创建后继续保存。</span></div>' +
        '<div class="row" style="margin-top:9px">' +
          '<button class="btn btn-sm">' + ic('plus') + '创建该目录</button>' +
          '<span class="hintline">' + ic('info') + '创建后将立即重新校验</span></div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>校验结果</h4><div class="line"></div></div>' +
        '<div class="kv"><span class="k">绝对路径</span><span class="v ok" style="color:var(--patina)">通过 · 非相对路径</span></div>' +
        '<div class="kv"><span class="k">路径存在</span><span class="v" style="color:var(--clay)">未通过 · 目录不存在</span></div>' +
        '<div class="kv"><span class="k">可写</span><span class="v dim">未校验</span></div>' +
      '</section>' +
      '<section class="sect">' +
        '<div class="sect-h"><h4>归属</h4><div class="line"></div></div>' +
        '<div class="grid2">' +
          '<div><div class="lab">目录类型</div><div class="inp sel">归档' + ic('caret', 'caret') + '</div></div>' +
          '<div><div class="lab">主目录</div><div class="inp sel">普通目录' + ic('caret', 'caret') + '</div></div>' +
        '</div>' +
        '<div class="hintline" style="margin-top:8px">' + ic('info') + '设为「主目录」会自动取消该类型原来的主目录。</div>' +
      '</section>' +
    '</div>' +
    '<div class="dfoot"><span class="hintline bad">' + ic('alert') + '路径不存在，暂时无法保存</span>' +
      '<div class="rg"><button class="btn">取消</button>' +
      '<button class="btn btn-primary" style="opacity:.45;box-shadow:none">保存</button></div></div>' +
  '</aside>';

const dirForm = () => dirsList([]).replace('</body></html>', dirDrawer() + '</body></html>');

/* ================= 19 对账 · 执行 ================= */
const CATS = [
  ['文件缺失', '资源记录存在，但磁盘上找不到对应文件或目录', 8],
  ['未登记文件', '磁盘上存在文件或目录，但没有任何资源记录指向它', 11],
  ['重复编号', '同一编号被多条资源使用', 2],
  ['流水号异常', '编号流水号跳号或超出该类型已分配范围', 3],
  ['孤儿扩展值', '扩展字段值找不到对应资源或字段定义', 3]
];

const reconcileRun = () => {
  const head = topbarOf('对账',
    '<span>只读检查</span><i></i><span>不计算哈希</span><i></i><span>不提供修复动作</span>',
    '<button class="btn">' + ic('download') + '导出差异清单</button>');
  const body =
    '<div class="pane tight">' +
      '<div class="panel">' +
        '<div class="panel-h"><h3>检查参数</h3><span class="cnt">执行中不可修改</span></div>' +
        '<div class="panel-b" style="flex-direction:row;align-items:flex-end;gap:14px">' +
          '<div style="width:300px"><div class="lab">目录类型</div>' +
            '<div class="seg"><b>归档</b><b class="on">资源</b></div></div>' +
          '<div style="width:200px"><div class="lab">资源类型</div><div class="inp sel">全部类型' + ic('caret', 'caret') + '</div></div>' +
          '<div style="width:200px"><div class="lab">检查范围</div><div class="inp sel">全量' + ic('caret', 'caret') + '</div></div>' +
          '<div class="spacer"></div>' +
          '<button class="btn btn-primary">' + ic('scale') + '开始检查</button>' +
        '</div>' +
      '</div>' +
      '<div class="split narrow">' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>差异分类</h3></div>' +
          '<div class="panel-b flush" style="padding:8px 0">' + CATS.map(c =>
            '<div class="drow" style="border-top:0;height:41px"><span class="p" style="font-family:var(--sans);color:var(--ink-2)">' + c[0] + '</span>' +
            '<span class="n mono" style="color:' + (c[2] ? 'var(--clay)' : 'var(--mute-2)') + '">' + c[2] + '</span></div>').join('') +
            '<div class="drow" style="border-top:1px solid var(--line);height:41px"><span class="p" style="font-family:var(--sans);color:var(--ink)">合计</span>' +
            '<span class="n mono" style="color:var(--ink)">27</span></div>' +
          '</div>' +
        '</div>' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>执行进度</h3><span class="cnt">扫描资源目录主目录</span>' +
            '<div class="r"><span class="badge warn">进行中</span></div></div>' +
          '<div class="panel-b" style="gap:14px">' +
            '<div class="runbox">' +
              '<div class="prog"><i style="width:62%"></i></div>' +
              '<div class="runline"><span>已扫描 <b class="mono">3,208</b> / <b class="mono">4,712</b> 个条目</span>' +
                '<span class="spacer"></span><span>已用 <b class="mono">00:42</b></span></div>' +
              '<div class="runline"><span>当前</span><span class="mono" style="overflow:hidden;text-overflow:ellipsis;white-space:nowrap">E:\\Media\\资源库\\ANIME_000086\\EP02.mkv</span></div>' +
            '</div>' +
            '<div class="hintline">' + ic('info') + '检查过程只读取目录与记录，不修改任何数据；可随时中断，已发现的差异会保留在本次结果中。</div>' +
            '<div class="dgroups" style="padding:0">' +
              '<div class="dgroup"><div class="dgh">' + ic('file') + '<span>文件缺失</span><span class="n">8</span>' + ic('caret', 'caret') + '</div></div>' +
              '<div class="dgroup"><div class="dgh">' + ic('folder') + '<span>未登记文件</span><span class="n">11</span>' + ic('caret', 'caret') + '</div></div>' +
              '<div class="dgroup"><div class="dgh">' + ic('copy') + '<span>重复编号</span><span class="n">2</span>' + ic('caret', 'caret') + '</div></div>' +
            '</div>' +
          '</div>' +
          '<div class="panel-f"><span class="hintline">' + ic('info') + '中断后结果仅包含已扫描部分</span>' +
            '<div class="rg"><button class="btn">中断检查</button></div></div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '对账', title: '对账', head: head, body: body });
};

/* ================= 20 对账 · 差异清单 ================= */
const DIFFROWS = [
  ['ANIME_000087', '潮声 Echoes of the Tide', 'E:\\Media\\资源库\\ANIME_000087', '目录不存在'],
  ['ANIME_000086', '银河邮差', 'E:\\Media\\资源库\\ANIME_000086\\EP02.mkv', '文件不存在'],
  ['COMIC_000412', '盐与月', 'E:\\Media\\资源库\\COMIC_000412', '目录不存在'],
  ['GAME_000041', 'Long Way Home', 'E:\\Media\\资源库\\GAME_000041\\data.pak', '文件不存在'],
  ['DOUJIN_000233', '第五号温室', 'E:\\Media\\资源库\\DOUJIN_000233', '目录不存在'],
  ['COMIC_000411', '夜行图书馆', 'E:\\Media\\资源库\\COMIC_000411\\vol.2.cbz', '文件不存在'],
  ['ANIME_000085', '苔与光', 'E:\\Media\\资源库\\ANIME_000085', '目录不存在'],
  ['DOUJIN_000232', '夏日残响', 'E:\\Media\\资源库\\DOUJIN_000232\\cover.jpg', '文件不存在']
];

const reconcileResult = () => {
  const head = topbarOf('对账 · 结果',
    '<span>检查时间 <b class="mono">2026-10-24 19:04</b></span><i></i><span>资源目录 · 全量</span><i></i><span>差异 <b class="mono">27</b> 项</span>',
    '<button class="btn">' + ic('download') + '导出差异清单</button><button class="btn">重新检查</button>');
  const body =
    '<div class="pane tight">' +
      '<div class="banner">' + ic('info') +
        '<span>本页只展示差异结果，<b>不提供任何修复动作</b>。需要处理时请按差异类型回到资源、目录配置或字段管理中人工核对。</span></div>' +
      '<div class="split narrow">' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>差异分类</h3><span class="cnt">27</span></div>' +
          '<div class="panel-b flush" style="padding:7px 6px">' +
            '<div class="tn on"><span class="tw"></span><span>全部差异</span><span class="num">27</span></div>' +
            CATS.map(c => '<div class="tn"><span class="tw"></span><span>' + c[0] + '</span><span class="num">' + c[2] + '</span></div>').join('') +
          '</div>' +
        '</div>' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>文件缺失</h3><span class="cnt">8 项</span>' +
            '<div class="r"><button class="btn btn-sm btn-plain">' + ic('copy') + '复制全部路径</button></div></div>' +
          '<div class="panel-b flush">' +
            '<div class="tablewrap"><table>' +
              '<colgroup><col style="width:150px"><col style="width:220px"><col><col style="width:110px"></colgroup>' +
              '<thead><tr><th>编号</th><th>标题</th><th>期望路径</th><th>差异</th></tr></thead>' +
              '<tbody>' + DIFFROWS.map(d =>
                '<tr><td><span class="code">' + d[0] + '</span></td><td><span class="auth">' + d[1] + '</span></td>' +
                '<td><span class="dt dim" style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">' + d[2] + '</span></td>' +
                '<td><span class="badge bad">' + d[3] + '</span></td></tr>').join('') +
              '</tbody></table></div>' +
          '</div>' +
          '<div class="panel-f"><span class="hintline">' + ic('info') + '导出内容与当前分类一致，格式为 xlsx</span>' +
            '<div class="rg"><button class="btn">上一类</button><button class="btn">下一类</button></div></div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '对账', title: '对账 · 结果', head: head, body: body });
};


/* ================= 21 字典管理 ================= */
const dictTree = () =>
  '<div class="tree">' +
    '<div class="tn"><span class="tw">' + ic('right') + '</span>' + ic('download') + '<span>下载状态</span><span class="num">3</span></div>' +
    '<div class="tn on"><span class="tw">' + ic('caret') + '</span>' + ic('layers') + '<span>资源类型</span><span class="num">6</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>漫画</span><span class="num">COMIC</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>同人</span><span class="num">DOUJIN</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>动画</span><span class="num">ANIME</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>AV</span><span class="num">AV</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>游戏</span><span class="num">GAME</span></div>' +
    '<div class="tn l3"><span class="tw"></span><span>剧集</span><span class="num">606</span></div>' +
    '<div class="tn"><span class="tw">' + ic('right') + '</span>' + ic('file') + '<span>文件类型</span><span class="num">4</span></div>' +
    '<div class="tn"><span class="tw">' + ic('right') + '</span>' + ic('folder') + '<span>目录类型</span><span class="num">4</span></div>' +
    '<div class="tn"><span class="tw">' + ic('right') + '</span>' + ic('check') + '<span>修正情况</span><span class="num">3</span></div>' +
    '<div class="tn"><span class="tw">' + ic('right') + '</span>' + ic('user') + '<span>收藏状态</span><span class="num">3</span></div>' +
  '</div>';

const DICTROWS = [
  ['COMIC', '漫画', '漫画', '一级 · 内置', ''],
  ['DOUJIN', '同人', '同人', '一级 · 内置', ''],
  ['ANIME', '动画', '动画', '一级 · 内置', ''],
  ['AV', 'AV', 'AV', '一级 · 内置', ''],
  ['GAME', '游戏', '游戏', '一级 · 内置', ''],
  ['606', '剧集', '剧集', '二级 · 自定义', '父 动画']
];

const dictTable = (sels) =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:44px"><col style="width:130px"><col style="width:130px"><col><col style="width:150px"><col style="width:104px"></colgroup>' +
    '<thead><tr><th>' + chk(false) + '</th><th>key</th><th>value</th><th>label</th><th>属性</th><th>操作</th></tr></thead>' +
    '<tbody>' + DICTROWS.map(d => {
      const on = (sels || []).indexOf(d[0]) >= 0;
      return '<tr class="' + (on ? 'picked' : '') + '">' +
        '<td>' + chk(on) + '</td>' +
        '<td><span class="code">' + d[0] + '</span></td>' +
        '<td><span class="tcell">' + d[1] + '</span></td>' +
        '<td><span class="auth">' + d[2] + '</span></td>' +
        '<td><span class="badge ' + (d[3].indexOf('内置') >= 0 ? 'gray' : '') + '">' + d[3] + '</span></td>' +
        '<td><div class="acts-cell"><a class="lnk">改标签</a><button class="iconbtn">' + ic('dots') + '</button></div></td></tr>';
    }).join('') + '</tbody></table></div>';

const dictPage = (sels) => {
  const head = topbarOf('字典管理',
    '<span>内置项不可删除，只能改标签</span><i></i><span>按 id 升序，不提供排序</span>',
    '<button class="btn">' + ic('download') + '导出</button><button class="btn btn-primary">' + ic('plus') + '新增字典项</button>');
  const n = (sels || []).length;
  const batch = n
    ? '<div class="batch"><span>已选 <b class="cnt">' + n + '</b> 项</span><i class="sep"></i>' +
      '<span class="dim" style="font-size:11.5px">删除时逐项校验引用，被引用的项会跳过并提示</span>' +
      '<div class="bacts"><button class="btn btn-sm btn-danger">' + ic('trash') + '批量删除</button>' +
      '<button class="btn btn-sm btn-plain">取消选择</button></div></div>'
    : '';
  const body =
    '<div class="pane tight">' + batch +
      '<div class="split wide">' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>字典树</h3><span class="cnt">6 个大类</span></div>' +
          '<div class="panel-b flush">' + dictTree() + '</div>' +
        '</div>' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>资源类型</h3><span class="cnt">一级 5 · 二级 1</span>' +
            '<div class="r"><a class="lnk">新增二级</a></div></div>' +
          '<div class="panel-b flush">' + dictTable(sels) + '</div>' +
          '<div class="panel-f"><span class="hintline">' + ic('info') +
            '被资源、目录配置、下载记录、作者类型引用，或名下仍有扩展字段定义的字典项不可删除</span></div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '字典管理', title: '字典管理', head: head, body: body });
};

const dictList = () => dictPage([]);

/* ================= 22 字典 · 批量删除逐项校验 ================= */
const dictDeleteResult = () =>
  '<div class="confirm" style="width:620px">' +
    '<div class="ch"><h3>批量删除结果</h3>' +
      '<div class="cs"><span class="mono">3 项</span><i></i>删除 1 项 · 跳过 2 项</div></div>' +
    '<div class="cb">' +
      '<div class="subtable"><table>' +
        '<colgroup><col><col style="width:230px"><col style="width:80px"></colgroup>' +
        '<thead><tr><th>字典项</th><th>校验结果</th><th class="ta-r">状态</th></tr></thead>' +
        '<tbody>' +
          '<tr><td><span class="code">606</span> 剧集</td><td class="dim">已被 128 条资源引用</td><td class="ta-r"><span class="badge warn">跳过</span></td></tr>' +
          '<tr><td><span class="code">ANIME</span> 动画</td><td class="dim">名下仍有 3 个扩展字段定义</td><td class="ta-r"><span class="badge warn">跳过</span></td></tr>' +
          '<tr><td><span class="code">GAME</span> 游戏</td><td class="dim">无任何引用</td><td class="ta-r"><span class="badge ok">已删除</span></td></tr>' +
        '</tbody></table></div>' +
      '<div class="hintline" style="margin-top:10px">' + ic('info') +
        '被跳过的字典项保持原样，其余项照常删除，不做整批回滚。</div>' +
    '</div>' +
    '<div class="cf"><button class="btn btn-primary">知道了</button></div>' +
  '</div>';

const dictDelete = () =>
  dictPage(['606', 'ANIME', 'GAME']).replace('</body></html>', '<div class="overlay">' + dictDeleteResult() + '</div></body></html>');

/* ================= 23 字段管理 ================= */
const fieldTree = () =>
  '<div class="tree">' +
    '<div class="tn"><span class="tw"></span>' + ic('layers') + '<span>资源类型</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>漫画</span><span class="num">2</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>同人</span><span class="num">1</span></div>' +
    '<div class="tn l2 on"><span class="tw"></span><span>动画</span><span class="num">3</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>AV</span><span class="num">1</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>游戏</span><span class="num">2</span></div>' +
    '<div class="tn l2"><span class="tw"></span><span>剧集</span><span class="num">1</span></div>' +
  '</div>';

const FIELDS = [
  ['actor', '声优', 'text', '1', ''],
  ['code', '制作编号', 'text', '2', ''],
  ['version', '版本', 'text', '3', '']
];

const fieldTable = () =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:170px"><col><col style="width:120px"><col style="width:110px"><col style="width:120px"></colgroup>' +
    '<thead><tr><th>key</th><th>label</th><th>类型</th><th class="ta-r">sort_order</th><th>操作</th></tr></thead>' +
    '<tbody>' + FIELDS.map(f =>
      '<tr><td><span class="code">' + f[0] + '</span></td>' +
      '<td><span class="auth">' + f[1] + '</span></td>' +
      '<td><span class="badge gray mono" style="font-size:9.5px">' + f[2] + '</span></td>' +
      '<td class="mono ta-r dim" style="text-align:right">' + f[3] + '</td>' +
      '<td><div class="acts-cell"><a class="lnk">编辑</a><a class="lnk" style="color:var(--clay)">删除</a></div></td></tr>').join('') +
    '</tbody></table></div>';

const fieldsPage = () => {
  const head = topbarOf('字段管理',
    '<span>扩展字段按 sort_order 在资源表单中渲染</span><i></i><span>仅可挂在一级或二级资源类型上</span>',
    '<button class="btn">' + ic('download') + '导出</button><button class="btn btn-primary">' + ic('plus') + '新增字段</button>');
  const body =
    '<div class="pane tight">' +
      '<div class="split wide">' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>资源类型</h3><span class="cnt">共 6 种</span></div>' +
          '<div class="panel-b flush">' + fieldTree() + '</div>' +
          '<div class="panel-f"><span class="hintline">' + ic('info') + '二级资源类型也可挂载扩展字段</span></div>' +
        '</div>' +
        '<div class="panel">' +
          '<div class="panel-h"><h3>动画 · 扩展字段</h3><span class="cnt">3 个</span>' +
            '<div class="r"><span class="hintline">' + ic('info') + 'key 在同一资源类型内唯一</span></div></div>' +
          '<div class="panel-b flush">' + fieldTable() + '</div>' +
          '<div class="panel-f"><span class="hintline">' + ic('info') + '这些字段会出现在新增、编辑、归档的资源表单中</span></div>' +
        '</div>' +
      '</div>' +
    '</div>';
  return page({ nav: '字段管理', title: '字段管理', head: head, body: body });
};

/* ================= 24 字段 · 编辑（改类型冲突） ================= */
const fieldDialog = () =>
  '<div class="modal" style="width:660px">' +
    '<div class="mhead"><h3>编辑字段</h3>' +
      '<div class="msub">所属资源类型　动画<i></i><span class="mono">ANIME</span></div></div>' +
    '<div class="mbody">' +
      '<div class="grid2">' +
        '<div><div class="lab">key<span class="req">*</span></div><div class="inp mono">code</div></div>' +
        '<div><div class="lab">label<span class="req">*</span></div><div class="inp">制作编号</div></div>' +
        '<div><div class="lab">类型</div><div class="inp sel">数字 number' + ic('caret', 'caret') + '</div></div>' +
        '<div><div class="lab">sort_order</div><div class="inp mono">2</div></div>' +
      '</div>' +
      '<div class="banner bad" style="margin-top:12px">' + ic('alert') +
        '<span>修改类型需要校验存量值能否按新类型解析。检测到 <b>2 条</b>无法解析为数字的记录，保存会被拒绝。</span></div>' +
      '<div class="subtable" style="margin-top:10px"><table>' +
        '<colgroup><col style="width:150px"><col><col style="width:130px"></colgroup>' +
        '<thead><tr><th>资源编号</th><th>标题</th><th>当前值</th></tr></thead>' +
        '<tbody>' +
          '<tr><td><span class="code">ANIME_000086</span></td><td>银河邮差</td><td class="mono" style="color:var(--clay)">第一季</td></tr>' +
          '<tr><td><span class="code">ANIME_000085</span></td><td>苔与光</td><td class="mono" style="color:var(--clay)">OVA</td></tr>' +
        '</tbody></table></div>' +
      '<div class="hintline" style="margin-top:8px">' + ic('info') + '请先修正上述资源的字段值，或将类型改回 text。</div>' +
    '</div>' +
    '<div class="mfoot" style="justify-content:flex-start">' +
      '<button class="btn btn-plain" style="color:var(--clay)">' + ic('trash') + '删除字段</button>' +
      '<div style="margin-left:auto;display:flex;gap:9px"><button class="btn">取消</button>' +
      '<button class="btn btn-primary" style="opacity:.45;box-shadow:none">保存</button></div>' +
    '</div>' +
  '</div>';

const fieldEdit = () => fieldsPage().replace('</body></html>', '<div class="overlay">' + fieldDialog() + '</div></body></html>');

/* ================= 25 日志 · 列表 ================= */
const LOGS = [
  ['2026-10-24 19:04:12', 'INFO', '对账完成：资源目录全量检查 4,712 个条目，差异 27 项（文件缺失 8 / 未登记 11 / 重复编号 2 / 流水号异常 3 / 孤儿扩展值 3）', ''],
  ['2026-10-24 18:52:40', 'WARN', '归档失败：E:\\Archive\\2025冬番\\银河邮差 目标目录创建失败，已回滚，来源记录保持「已下载」状态', 'bad'],
  ['2026-10-24 18:52:39', 'INFO', '归档开始：来源 目录扫描，扫描范围 E:\\Archive\\2025冬番，一级 6 条 / 二级 9 条', ''],
  ['2026-10-24 17:31:08', 'INFO', '资源修改：ANIME_000087 潮声 Echoes of the Tide，字段「修正情况」由「无修正」改为「修正」', ''],
  ['2026-10-24 16:20:55', 'ERROR', '打开资源失败：ANIME_000087 路径 E:\\Media\\资源库\\ANIME_000087 不存在', 'bad'],
  ['2026-10-24 15:47:21', 'INFO', '下载记录状态变更：3 条记录由「待下载」推进为「已下载」', ''],
  ['2026-10-24 14:12:03', 'INFO', '作者新增：水无月，收藏状态「完全收藏」，作者类型 同人', ''],
  ['2026-10-24 11:08:37', 'WARN', '字典删除跳过：606 剧集 被 128 条资源引用，未删除', 'warn'],
  ['2026-10-24 10:30:02', 'INFO', '字段修改：ANIME 的 version 由 text 改为 text，sort_order 由 4 改为 3', ''],
  ['2026-10-24 09:15:44', 'INFO', '目录配置变更：新增 E:\\Media\\待整理（资源 · 普通目录）', ''],
  ['2026-10-24 08:00:01', 'INFO', '系统启动：SQLite 数据库连接正常，版本 v0.3', '']
];

const logTable = () =>
  '<div class="tablewrap"><table>' +
    '<colgroup><col style="width:170px"><col style="width:100px"><col><col style="width:96px"></colgroup>' +
    '<thead><tr><th>时间</th><th>类型</th><th>内容摘要</th><th>操作</th></tr></thead>' +
    '<tbody>' + LOGS.map(l =>
      '<tr><td><span class="dt">' + l[0] + '</span></td>' +
      '<td><span class="badge ' + (l[1] === 'INFO' ? 'gray' : l[1] === 'WARN' ? 'warn' : 'bad') + ' mono" style="font-size:9.5px">' + l[1] + '</span></td>' +
      '<td><span class="tcell" style="display:block;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;color:var(--ink-2)">' + l[2] + '</span></td>' +
      '<td><div class="acts-cell"><a class="lnk">详情</a></div></td></tr>').join('') +
    '</tbody></table></div>';

const logsPage = () => {
  const head = topbarOf('日志',
    '<span>共 <b class="mono">12,846</b> 条</span><i></i><span>只追加，不可编辑与删除</span><i></i><span>永久保留</span>',
    '<button class="btn">' + ic('download') + '导出</button>');
  const filters =
    '<div class="filters">' +
      '<div class="search">' + ic('search') + '<span>搜索日志内容</span><kbd class="kbd">Ctrl K</kbd></div>' +
      sel('w-corr', '全部级别') +
      '<div class="dates">' + ic('calendar') + '<span>2026-10-01</span><span class="arrow">→</span><span>2026-10-24</span></div>' +
      '<button class="reset">重置</button>' +
      '<div class="fright"><span class="hintline">' + ic('info') + '内容超过 100 字截断，点行查看完整内容</span>' +
        sel('w-sort', '时间倒序') + '</div>' +
    '</div>';
  const content = '<div class="content">' + logTable() +
    '<footer class="pager"><span class="count">显示第 <b class="mono">1–20</b> 条，共 <b class="mono">12,846</b> 条</span>' +
      '<div class="pages"><button class="pg nav">' + ic('left') + '</button><button class="pg on">1</button><button class="pg">2</button><button class="pg">3</button>' +
      '<span class="pg ell">…</span><button class="pg">643</button><button class="pg nav">' + ic('right') + '</button></div>' +
      '<div class="per"><span>每页</span>' + sel('', '20 条') + '</div></footer></div>';
  return page({ nav: '日志', title: '日志', head: head, body: filters + content });
};

/* ================= 26 日志 · 详情 ================= */
const logDialog = () =>
  '<div class="modal" style="width:760px">' +
    '<div class="mhead"><h3>日志详情</h3>' +
      '<div class="msub">日志 <span class="mono">#12846</span></div>' +
      '<button class="dclose">' + ic('close') + '</button></div>' +
    '<div class="mbody">' +
      '<div class="grid2" style="gap:0 18px">' +
        '<div class="kv"><span class="k">时间</span><span class="v mono">2026-10-24 17:31:08</span></div>' +
        '<div class="kv"><span class="k">类型</span><span class="v"><span class="badge gray mono" style="font-size:9.5px">INFO</span></span></div>' +
      '</div>' +
      '<div class="lab" style="margin-top:14px">内容</div>' +
      `<div class="codeblk">资源修改：ANIME_000087 潮声 Echoes of the Tide
<span class="hl">字段「修正情况」</span>
  <span class="del">改前：501 无修正</span>
  <span class="add">改后：502 修正</span>
<span class="hl">字段「日期」</span>
  <span class="del">改前：2025-11-02</span>
  <span class="add">改后：2025-11-04</span>
<span class="hl">字段「备注」</span>
  改前：（空）
  改后：含 12 集，外挂简繁字幕；第 4 集音轨已替换。</div>` +
      '<div class="hintline" style="margin-top:9px">' + ic('info') + '日志只追加、不可编辑与删除，永久保留。</div>' +
    '</div>' +
    '<div class="mfoot"><button class="btn">' + ic('copy') + '复制内容</button>' +
      '<div style="margin-left:auto"><button class="btn btn-primary">关闭</button></div></div>' +
  '</div>';

const logDetail = () => logsPage().replace('</body></html>', '<div class="overlay">' + logDialog() + '</div></body></html>');



/* ================= 27 导入 · 弹窗 ================= */
const importDialog = () =>
  '<div class="modal" style="width:760px">' +
    '<div class="mhead"><h3>导入资源</h3>' +
      '<div class="msub">先下载模板填写，再选择文件；预检通过后整批写入，预检未通过不写入任何行</div>' +
      '<button class="dclose">' + ic('close') + '</button></div>' +
    '<div class="mbody">' +
      '<div class="lab">导入模板</div>' +
      '<div class="tpl">' + ic('file') +
        '<div class="tname" style="flex:1">资源导入模板.xlsx</div>' +
        '<div style="flex:none"><button class="btn btn-sm">' + ic('download') + '下载模板</button></div>' +
      '</div>' +

      '<div class="lab" style="margin-top:14px">选择文件</div>' +
      '<div class="drop">' + ic('file') +
        '<span class="fname">resource-import-2026-10.xlsx</span>' +
        '<span class="fmeta">128 行 · 42 KB</span>' +
        '<div style="margin-left:auto;display:flex;gap:8px"><button class="btn btn-sm">更换文件</button>' +
        '<button class="btn btn-sm btn-plain">清空</button></div>' +
      '</div>' +

      '<div class="lab" style="margin-top:14px">导入模式</div>' +
      '<div class="seg"><b class="on">增量</b><b>覆盖</b></div>' +
      '<div class="hintline" style="margin-top:7px;line-height:1.7">' + ic('info') +
        '增量：按编号匹配，已存在的更新、不存在的新增，不删除任何记录。覆盖：文件视为全集，文件中缺失的记录会被删除（磁盘文件不动），执行前自动导出备份。</div>' +

      '<div class="lab" style="margin-top:14px">预检结果</div>' +
      '<div class="stats">' +
        '<div><span class="sk">新增</span><span class="sv">96</span></div>' +
        '<div><span class="sk">更新</span><span class="sv">30</span></div>' +
        '<div><span class="sk">删除</span><span class="sv">0</span></div>' +
        '<div><span class="sk">错误</span><span class="sv bad">2</span></div>' +
      '</div>' +
      '<div class="subtable plain" style="margin-top:10px"><table>' +
        '<colgroup><col style="width:76px"><col style="width:152px"><col></colgroup>' +
        '<thead><tr><th>行号</th><th>编号</th><th>无法导入的原因</th></tr></thead>' +
        '<tbody>' +
          '<tr><td><span class="mono dim">第 12 行</span></td><td><span class="code">COMIC_000412</span></td>' +
            '<td class="tcell">资源类型「画漫」不在字典中</td></tr>' +
          '<tr><td><span class="mono dim">第 87 行</span></td><td><span class="code">ANIME_000090</span></td>' +
            '<td class="tcell">作者「三重野」不存在，增量模式不会自动创建作者</td></tr>' +
        '</tbody></table></div>' +
      '<div class="banner bad" style="margin-top:10px">' + ic('alert') +
        '<span>预检未通过：存在 <b>2</b> 行无法解析。修正后重新预检，整批不会写入。</span></div>' +
    '</div>' +
    '<div class="mfoot"><button class="btn btn-plain">' + ic('download') + '下载预检报告</button>' +
      '<div style="margin-left:auto;display:flex;gap:9px"><button class="btn">取消</button>' +
      '<button class="btn">重新预检</button>' +
      '<button class="btn btn-primary" style="opacity:.45;box-shadow:none">开始导入</button></div>' +
    '</div>' +
  '</div>';

const importResource = () =>
  page({ view: 'list', sels: [] }).replace('</body></html>', '<div class="overlay">' + importDialog() + '</div></body></html>');

/* ================= 索引页 ================= */
const GALLERY = [
  ['资源', '列表、卡片、详情与二级资源；本模块的视觉基准', [
    ['01-resource-list', '资源列表', '列表视图：筛选常驻，选中后出现批量条'],
    ['02-resource-cards', '资源卡片', '封面为主，五列网格，可切回列表'],
    ['03-resource-detail', '资源详情', '抽屉：编号、基础信息、文件与封面、二级资源'],
    ['04-secondary-create', '新增二级资源', '在父目录内选文件，继承类型 / 作者 / 日期'],
    ['05-delete-confirm', '删除确认', '级联删除的二次确认'],
    ['06-file-missing', '文件缺失', '打开失败时的提示与路径']
  ]],
  ['归档', '两种来源分开入口，各自成批，不混批', [
    ['07-archive-entry', '归档入口', '下载记录 / 目录扫描两个来源与归档规则'],
    ['08-archive-scan', '目录扫描', '选归档目录下的子目录作为扫描范围'],
    ['09-archive-review', '确认一级清单', '一级逐条确认，展开勾选其二级条目'],
    ['10-archive-edit', '逐条编辑', '一级与二级共用同一张资源表单']
  ]],
  ['下载记录', '状态只前进：待下载 → 已下载 → 已归档', [
    ['11-downloads-list', '下载记录列表', '链接为关键字，批量推进需整批合规'],
    ['12-download-new', '新增下载记录', '已下载路径在转为已下载时必填'],
    ['13-download-reject', '批量推进被拒', '整批拒绝，不做部分处理']
  ]],
  ['作者', '名称、作者类型、收藏状态与截至日期', [
    ['14-authors-list', '作者列表', '作者类型多选，收藏状态单一取值'],
    ['15-author-form', '编辑作者', '截至日期只做展示，不参与筛选'],
    ['16-author-delete', '删除作者', '级联删除其资源与作者类型']
  ]],
  ['目录配置', '归档 / 资源 / 日志 / 备份，同类型主目录唯一', [
    ['17-dirs-list', '目录列表', '主目录标记与切换，批量删除'],
    ['18-dir-form', '新增目录', '保存前校验存在性与可写性']
  ]],
  ['对账', '只读扫描，只展示差异，不提供修复动作', [
    ['19-reconcile-run', '对账执行', '选范围后扫描，可中断并查看进度'],
    ['20-reconcile-result', '差异结果', '五类差异清单，可导出']
  ]],
  ['字典管理', '三级树，内置项只能改标签', [
    ['21-dict-list', '字典列表', '一级分类 / 二级选项 / 资源类型下的三级'],
    ['22-dict-delete', '批量删除结果', '逐项校验引用，被引用项跳过']
  ]],
  ['字段管理', '按资源类型维护扩展字段', [
    ['23-fields-list', '字段列表', 'key、label、类型与 sort_order'],
    ['24-field-edit', '编辑字段', '改类型前先校验存量值能否解析']
  ]],
  ['日志', '只追加，不可编辑与删除', [
    ['25-logs-list', '日志列表', '内容摘要一行，点行看完整内容'],
    ['26-log-detail', '日志详情', '时间、类型与完整内容，含改前改后']
  ]],
  ['通用', '导入导出与模板', [
    ['27-import-resource', '资源导入', '弹窗：模板下载、增量 / 覆盖与预检结果']
  ]]
];

const galleryHtml = () => {
  const cards = GALLERY.map(([label, note, items]) =>
    '<section class="grp">' +
      '<div class="gh"><h2>' + label + '</h2><span class="gn">' + note + '</span></div>' +
      '<div class="cards">' + items.map(([file, title, desc]) =>
        '<a class="card" href="' + file + '.html">' +
          '<div class="shot"><img src="../shots/' + file + '.png" alt="' + title + '" loading="lazy"></div>' +
          '<div class="meta"><b>' + file.slice(0, 2) + ' · ' + title + '</b><span>' + desc + '</span></div>' +
        '</a>').join('') +
      '</div>' +
    '</section>').join('');
  return '<!DOCTYPE html>\n<html lang="zh-CN"><head><meta charset="utf-8"><title>资源管理器 · 界面设计稿</title>' +
    '<style>' +
    ':root{--app:#F6F1E6;--surface:#FFFDF7;--line:#E2D8C3;--line-soft:#EDE6D5;--ink:#221F19;--ink-2:#453E33;--mute:#7B7365;--brass:#9A6B22;' +
    '--serif:"Noto Serif SC",serif;--sans:"Noto Sans SC",system-ui,sans-serif;--mono:"Cascadia Mono",monospace}' +
    '*{box-sizing:border-box}' +
    'body{margin:0;background:var(--app);color:var(--ink);font-family:var(--sans);-webkit-font-smoothing:antialiased}' +
    'header{padding:56px 48px 30px;border-bottom:1px solid var(--line)}' +
    'h1{font-family:var(--serif);font-size:34px;font-weight:600;margin:0;letter-spacing:.02em}' +
    '.sub{margin-top:12px;font-size:13px;color:var(--ink-2);line-height:1.9;max-width:760px}' +
    '.spec{margin-top:18px;font-size:11.5px;color:var(--mute);display:flex;gap:22px;flex-wrap:wrap;font-family:var(--mono)}' +
    '.spec b{color:var(--brass);font-weight:500}' +
    'main{padding:30px 48px 70px}' +
    '.grp{margin-bottom:34px}' +
    '.gh{display:flex;align-items:baseline;gap:14px;margin:26px 0 14px;padding-bottom:8px;border-bottom:1px solid var(--line)}' +
    '.gh h2{font-family:var(--serif);font-size:17px;font-weight:600;margin:0;letter-spacing:.04em}' +
    '.gh .gn{font-size:11.5px;color:var(--mute)}' +
    '.cards{display:grid;grid-template-columns:repeat(3,1fr);gap:22px}' +
    '.card{display:block;text-decoration:none;color:inherit;background:var(--surface);border:1px solid var(--line);border-radius:6px;overflow:hidden;transition:border-color .15s,box-shadow .15s}' +
    '.card:hover{border-color:#CBBE9F;box-shadow:0 6px 22px rgba(50,40,22,.10)}' +
    '.shot{position:relative;overflow:hidden;border-bottom:1px solid var(--line);background:var(--app);line-height:0}' +
    '.shot img{display:block;width:100%;height:auto}' +
    '.meta{padding:13px 15px 15px}' +
    '.meta b{display:block;font-family:var(--serif);font-size:14px;font-weight:600}' +
    '.meta span{display:block;margin-top:5px;font-size:11.5px;color:var(--mute);line-height:1.65}' +
    '</style></head><body>' +
    '<header>' +
      '<h1>资源管理器 · 界面设计稿</h1>' +
      '<div class="sub">亮色纸质档案风。编号是骨架，黄铜色只留给编号与主操作；其余靠细线、留白与字号建立秩序。<br>' +
      '9 个模块、26 个画面各自独立成页，点开任一画面可查看 1440 × 900 原尺寸。本稿只做视觉与信息层级，不含交互逻辑。</div>' +
      '<div class="spec"><span>范围　<b>归档 / 资源 / 下载记录 / 作者 / 目录配置 / 对账 / 字典 / 字段 / 日志</b></span>' +
      '<span>画布　<b>1440 × 900</b></span><span>画面　<b>26</b></span><span>版本　<b>v2</b></span></div>' +
    '</header><main>' + cards + '</main></body></html>';
};

const files = {
  '01-resource-list.html': page({ view: 'list', sels: ['ANIME_000087', 'DOUJIN_000233', 'COMIC_000411'] }),
  '02-resource-cards.html': page({ view: 'cards' }),
  '03-resource-detail.html': page({ view: 'list', open: 'ANIME_000087', extra: drawer() }),
  '04-secondary-create.html': page({ view: 'list', open: 'ANIME_000087', extra: '<div class="overlay">' + modalNew() + '</div>' }),
  '05-delete-confirm.html': page({ view: 'list', open: 'ANIME_000087', extra: '<div class="overlay">' + dialogDelete() + '</div>' }),
  '06-file-missing.html': page({ view: 'list', open: 'ANIME_000087', extra: toastMissing() }),

  '07-archive-entry.html': archiveEntry(),
  '08-archive-scan.html': archiveScan(),
  '09-archive-review.html': archiveReview(),
  '10-archive-edit.html': archiveEdit(),
  '11-downloads-list.html': downloadsList([
    'https://example.org/post/salt-and-moon',
    'https://example.org/post/greenhouse-05',
    'https://example.org/post/first-snow'
  ]),
  '12-download-new.html': downloadNew(),
  '13-download-reject.html': downloadReject(),
  '14-authors-list.html': authorsList(['白井悠', '早雾']),
  '15-author-form.html': authorForm(),
  '16-author-delete.html': authorDelete(),
  '17-dirs-list.html': dirsList(['E:\\Archive\\2025冬番', 'E:\\Media\\待整理']),
  '18-dir-form.html': dirForm(),
  '19-reconcile-run.html': reconcileRun(),
  '20-reconcile-result.html': reconcileResult(),
  '21-dict-list.html': dictList(),
  '22-dict-delete.html': dictDelete(),
  '23-fields-list.html': fieldsPage(),
  '24-field-edit.html': fieldEdit(),
  '25-logs-list.html': logsPage(),
  '26-log-detail.html': logDetail(),
  '27-import-resource.html': importResource(),
  'index.html': galleryHtml()
};

for (const name of Object.keys(files)) {
  writeFileSync(new URL('./' + name, import.meta.url), files[name]);
  console.log(name, (files[name].length / 1024).toFixed(1) + 'KB');
}
