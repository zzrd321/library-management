/*
 * Swagger UI 界面中文化（本地增强，不修改 swagger-ui-bundle 本体）。
 *
 * 原理：Swagger UI 4.x 没有内置 i18n，本脚本在渲染完成后遍历 DOM 文本节点，
 * 把已知的英文界面文案替换为中文；MutationObserver 负责在 React 重新渲染后
 * 再次翻译（仅替换文本完全匹配的节点，不动代码块、示例值等用户内容）。
 */
(function () {
  "use strict";

  var TEXT = {
    // 顶部 / 全局
    "Authorize": "授权",
    "Servers": "服务器",
    "Server": "服务器",
    "Select a server": "选择服务器",
    "Download": "下载",
    "Available authorizations": "可用的授权方式",
    "Close": "关闭",
    "Logout": "退出",
    "Scopes": "授权范围",

    // 操作卡片
    "Try it out": "试一试",
    "Clear": "清空",
    "Cancel": "取消",
    "Execute": "执行",
    "Parameters": "请求参数",
    "Request body": "请求体",
    "Responses": "响应",
    "Response": "响应",
    "Server response": "服务器响应",
    "Response body": "响应体",
    "Response headers": "响应头",
    "Code": "状态码",
    "Details": "详情",
    "Example Value": "示例值",
    "Schema": "数据结构",
    "Media type": "媒体类型",
    "Links": "关联",
    "No links": "无关联",
    "Description": "说明",
    "Name": "名称",
    "Type": "类型",
    "In": "位置",
    "Value": "值",
    "Required": "必填",
    "required": "必填",
    "Deprecated": "已弃用",
    "Expand operation": "展开操作",
    "Collapse operation": "折叠操作",
    "Copy to clipboard": "复制到剪贴板",
    "Copied!": "已复制！",
    "Request URL": "请求地址",
    "Curl": "curl 命令",
    "curl": "curl 命令",
    "Loading...": "加载中…",
    "Failed to fetch.": "请求失败，请确认服务是否运行。",
    "No operations defined in spec!": "接口定义中没有可用的操作！",
    "Undocumented": "未编写说明",
    "This operation does not accept a request body.": "该操作不接受请求体。",
    "Successful Response": "请求成功",
    "Validation Error": "参数校验失败",
    "Controls": "控制",
    "header.": "请求头。",
    "Response content type": "响应内容类型",
    "Response Content Type": "响应内容类型",

    // 搜索 / 模型
    "Filter by tag": "按标签筛选",
    "Filter": "筛选",
    "Schemas": "数据模型",
    "Models": "数据模型",
    "Expand all": "全部展开",
    "Collapse all": "全部折叠",
    "Select a definition": "选择定义",
    "No parameters": "无参数"
  };

  function translateTextNode(node) {
    var raw = node.nodeValue;
    if (!raw) {
      return;
    }
    var key = raw.trim();
    if (!key || !Object.prototype.hasOwnProperty.call(TEXT, key)) {
      return;
    }
    var lead = raw.match(/^\s*/)[0];
    var tail = raw.match(/\s*$/)[0];
    var next = lead + TEXT[key] + tail;
    if (next !== raw) {
      node.nodeValue = next;
    }
  }

  function translateAttributes(el) {
    if (el.hasAttribute("placeholder")) {
      var p = el.getAttribute("placeholder").trim();
      if (Object.prototype.hasOwnProperty.call(TEXT, p)) {
        el.setAttribute("placeholder", TEXT[p]);
      }
    }
    if (el.hasAttribute("title")) {
      var t = el.getAttribute("title").trim();
      if (Object.prototype.hasOwnProperty.call(TEXT, t)) {
        el.setAttribute("title", TEXT[t]);
      }
    }
  }

  function translateTree(root) {
    if (!root) {
      return;
    }
    if (root.nodeType === Node.TEXT_NODE) {
      translateTextNode(root);
      return;
    }
    if (root.nodeType !== Node.ELEMENT_NODE) {
      return;
    }

    var tag = root.tagName.toLowerCase();
    if (tag === "pre" || tag === "code" || tag === "textarea" ||
        tag === "script" || tag === "style") {
      return;
    }

    translateAttributes(root);

    var walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT, null);
    var nodes = [];
    while (walker.nextNode()) {
      nodes.push(walker.currentNode);
    }
    for (var i = 0; i < nodes.length; i += 1) {
      translateTextNode(nodes[i]);
    }

    var attributed = root.querySelectorAll("[placeholder], [title]");
    for (var j = 0; j < attributed.length; j += 1) {
      translateAttributes(attributed[j]);
    }
  }

  var pending = null;

  function refresh() {
    if (pending) {
      return;
    }
    pending = window.setTimeout(function () {
      pending = null;
      translateTree(document.getElementById("swagger-ui") || document.body);
    }, 40);
  }

  function start() {
    refresh();
    var target = document.getElementById("swagger-ui") || document.body;
    new MutationObserver(refresh).observe(target, {
      childList: true,
      subtree: true,
      characterData: true
    });
    // 首次加载后补一次，覆盖异步渲染的接口区域
    window.setTimeout(refresh, 300);
    window.setTimeout(refresh, 1200);
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", start);
  } else {
    start();
  }
}());
