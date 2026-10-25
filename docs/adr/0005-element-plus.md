# ADR 0005：界面统一使用 Element Plus 组件库

## 状态

已接受（2026-10-25）

## 背景

界面最初是手写的原生表格、输入框、按钮与分页器。页面变多后（列表、卡片、表单、日志、弹窗），
手写控件的状态管理（分页、日期选择、下拉、表格空态、对话框）逐页重复，也难与设计稿保持一致。备选方案：

- 继续手写：自由度最大，但每页重写一遍分页、选择器与弹窗焦点管理，重复块会持续累积；
- 只引部分第三方控件（如仅分页/日期）：表格与表单体系仍要自己维护，收益不完整；
- 全量引入 Element Plus：Vue 3 生态成熟、中文 locale 齐备、组件覆盖本项目全部交互形态。

## 决策

1. 前端依赖 Element Plus 2.14，在 `apps/web/src/main.ts` 全量注册（`app.use(ElementPlus, { locale: zhCn })`）
   并引入官方样式；不用 unplugin 按需引入——少两个构建期依赖，桌面单 exe 对包体不敏感。
2. 视觉不另起炉灶：新增 `apps/web/src/styles/element-theme.css`，把 `--el-color-primary` 等变量映射到
   `src/styles/tokens.css` 的设计 token（纸质档案风，主色 `--brass` #9a6b22），并统一表头/行高/菜单激活态。
   页面只写布局类，不在 feature 内复制组件库私有样式。
3. 交互形态固定：列表 `el-table` + `el-pagination`、表单 `el-form`/`el-input`/`el-select`/`el-date-picker`、
   弹窗 `el-dialog`、提示 `el-alert`、标签 `el-tag`、导航 `el-menu`。新增页面照此选型，不手写等价控件。
4. 测试沿用真实插件：组件单测在 `mount` 时传入 `global.plugins: [ElementPlus]`，选择器以 `data-test` 为准，
   避免依赖组件库内部类名。

## 后果

- 前端构建产物变大（JS 约 1.0 MB、CSS 约 370 kB，build 会报 >500 kB chunk 警告）；桌面形态从本地加载，可接受。
- 组件库升级需要回归 `element-theme.css`：映射依赖 `--el-*` 变量与少量内部类名（`.el-table` 表头、`.el-menu.nav`）。
- 设计稿里的自定义表达（卡片点阵、编号等宽字体）仍由各 feature 的少量布局样式实现，主题层不接管。
- locale 固定 zh-cn：日期选择、分页与空态文案随之为中文，与需求文档语言一致。
