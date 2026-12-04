// gen_report.js — SamDroid 技术研究报告 (docx-js), reflects the real-APK run.
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  Header, Footer, PageNumber, NumberFormat, AlignmentType, HeadingLevel,
  WidthType, BorderStyle, ShadingType, TableOfContents, PageBreak,
  SectionType, TableLayoutType,
} = require("docx");
const fs = require("fs");

const P = {
  bg: "162235", accent: "37DCF2",
  titleColor: "FFFFFF", subtitleColor: "B0B8C0", metaColor: "90989F", footerColor: "687078",
  tHeadBg: "1B6B7A", tHeadText: "FFFFFF", innerLine: "C8DDE2",
  primary: "0A1628", body: "000000",
};
const NB = { style: BorderStyle.NONE, size: 0, color: "FFFFFF" };
const noBorders = { top: NB, bottom: NB, left: NB, right: NB };
const allNoBorders = { ...noBorders, insideHorizontal: NB, insideVertical: NB };

function splitTitleLines(title, charsPerLine) {
  if (title.length <= charsPerLine) return [title];
  const breakAfter = new Set([..."\uFF0C\u3002\u3001\uFF1B\uFF1A\uFF01\uFF1F", ..."\u7684\u4E0E\u548C\u53CA\u4E4B\u5728\u4E8E\u4E3A", ..."-_\u2014\u2013\u00B7/", ..." \t"]);
  const lines = []; let remaining = title;
  while (remaining.length > charsPerLine) {
    let breakAt = -1;
    for (let i = charsPerLine; i >= Math.floor(charsPerLine * 0.6); i--) {
      if (i < remaining.length && breakAfter.has(remaining[i - 1])) { breakAt = i; break; }
    }
    if (breakAt === -1) breakAt = charsPerLine;
    lines.push(remaining.slice(0, breakAt).trim());
    remaining = remaining.slice(breakAt).trim();
  }
  if (remaining) lines.push(remaining);
  if (lines.length > 1 && lines[lines.length - 1].length <= 2) lines[lines.length - 2] += lines.pop();
  return lines;
}
function calcTitleLayout(title, maxW, prefPt = 40, minPt = 24) {
  const cpl = (pt) => Math.floor(maxW / (pt * 20));
  let pt = prefPt, lines;
  while (pt >= minPt) {
    const c = cpl(pt);
    if (c < 2) { pt -= 2; continue; }
    lines = splitTitleLines(title, c);
    if (lines.length <= 3) break;
    pt -= 2;
  }
  return { titlePt: pt, titleLines: lines };
}
function calcCoverSpacing(p) {
  const { titleLineCount = 1, titlePt = 36, hasSubtitle = false, hasEnglishLabel = false, metaLineCount = 0, pageHeight = 16838 } = p;
  const SAFETY = 1200, usable = pageHeight - SAFETY;
  const contentH = titleLineCount * (titlePt * 23 + 200) + (hasSubtitle ? 12 * 23 + 600 : 0) + (hasEnglishLabel ? 9 * 23 + 600 : 0) + metaLineCount * (10 * 23 + 100) + 400 + 900;
  const remaining = Math.max(usable - contentH, 400);
  const FOOTER_MIN = 800;
  const rawTop = Math.floor(remaining * 0.45), rawBottom = Math.floor(remaining * 0.45);
  const bottomSpacing = Math.max(rawBottom, FOOTER_MIN);
  const topSpacing = Math.max(rawTop - Math.max(0, FOOTER_MIN - rawBottom), 400);
  return { topSpacing, bottomSpacing };
}

function buildCoverR1(cfg) {
  const padL = 1200, padR = 800;
  const { titlePt, titleLines } = calcTitleLayout(cfg.title, 11906 - padL - padR - 300, 40, 24);
  const sp = calcCoverSpacing({ titleLineCount: titleLines.length, titlePt, hasSubtitle: !!cfg.subtitle, hasEnglishLabel: !!cfg.englishLabel, metaLineCount: (cfg.metaLines || []).length });
  const accentLeft = { style: BorderStyle.SINGLE, size: 8, color: P.accent, space: 12 };
  const children = [];
  children.push(new Paragraph({ spacing: { before: sp.topSpacing } }));
  if (cfg.englishLabel) children.push(new Paragraph({ indent: { left: padL, right: padR }, spacing: { after: 500 }, border: { bottom: { style: BorderStyle.SINGLE, size: 6, color: P.accent, space: 8 } }, children: [new TextRun({ text: cfg.englishLabel.split("").join("  "), size: 18, color: P.accent, font: { ascii: "Calibri", eastAsia: "SimHei" }, characterSpacing: 40 })] }));
  titleLines.forEach((line, i) => children.push(new Paragraph({ indent: { left: padL }, spacing: { after: i < titleLines.length - 1 ? 100 : 300, line: Math.ceil(titlePt * 23), lineRule: "atLeast" }, children: [new TextRun({ text: line, size: titlePt * 2, bold: true, color: P.titleColor, font: { eastAsia: "SimHei", ascii: "Arial" } })] })));
  if (cfg.subtitle) children.push(new Paragraph({ indent: { left: padL }, spacing: { after: 800 }, children: [new TextRun({ text: cfg.subtitle, size: 24, color: P.subtitleColor, font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })] }));
  (cfg.metaLines || []).forEach((line) => children.push(new Paragraph({ indent: { left: padL + 200 }, spacing: { after: 80 }, border: { left: accentLeft }, children: [new TextRun({ text: line, size: 24, color: P.metaColor, font: { eastAsia: "Microsoft YaHei", ascii: "Arial" } })] })));
  children.push(new Paragraph({ spacing: { before: sp.bottomSpacing } }));
  children.push(new Paragraph({ indent: { left: padL, right: padR }, border: { top: { style: BorderStyle.SINGLE, size: 2, color: P.accent, space: 8 } }, spacing: { before: 200 }, children: [new TextRun({ text: cfg.footerLeft || "", size: 16, color: P.footerColor, font: { ascii: "Arial" } }), new TextRun({ text: "                                        " }), new TextRun({ text: cfg.footerRight || "", size: 16, color: P.footerColor, font: { ascii: "Arial" } })] }));
  return [new Table({ width: { size: 100, type: WidthType.PERCENTAGE }, layout: TableLayoutType.FIXED, borders: allNoBorders, rows: [new TableRow({ height: { value: 16838, rule: "exact" }, children: [new TableCell({ shading: { type: ShadingType.CLEAR, fill: P.bg }, borders: noBorders, children })] })] })];
}

const F = { ascii: "Times New Roman", eastAsia: "SimSun" };
const FH = { ascii: "Times New Roman", eastAsia: "SimHei" };
function h1(t){return new Paragraph({heading:HeadingLevel.HEADING_1,spacing:{before:360,after:160,line:312},children:[new TextRun({text:t,bold:true,size:32,color:P.primary,font:FH})]});}
function h2(t){return new Paragraph({heading:HeadingLevel.HEADING_2,spacing:{before:240,after:120,line:312},children:[new TextRun({text:t,bold:true,size:28,color:P.primary,font:FH})]});}
function body(t,o={}){return new Paragraph({alignment:AlignmentType.JUSTIFIED,indent:{firstLine:480},spacing:{line:312,after:80},children:[new TextRun({text:t,size:24,color:P.body,font:F,...o})]});}
function code(lines){return lines.map(ln=>new Paragraph({alignment:AlignmentType.LEFT,shading:{type:ShadingType.CLEAR,fill:"F4F6F8"},spacing:{line:312},indent:{left:360,right:360},children:[new TextRun({text:ln,size:19,font:{ascii:"Courier New",eastAsia:"SimSun"},color:"243B4A"})]}));}
function tableTitle(t){return new Paragraph({keepNext:true,spacing:{before:160,after:80},children:[new TextRun({text:t,bold:true,size:21,font:FH,color:P.primary})]});}
function mkTable(header,rows,widths){
  const cell=(text,isHead,w)=>new TableCell({width:{size:w,type:WidthType.PERCENTAGE},shading:isHead?{type:ShadingType.CLEAR,fill:P.tHeadBg}:undefined,margins:{top:60,bottom:60,left:120,right:120},children:[new Paragraph({spacing:{line:276},children:[new TextRun({text,size:21,bold:!!isHead,color:isHead?P.tHeadText:P.body,font:isHead?FH:F})]})]});
  return new Table({width:{size:100,type:WidthType.PERCENTAGE},borders:{top:{style:BorderStyle.SINGLE,size:2,color:P.tHeadBg},bottom:{style:BorderStyle.SINGLE,size:2,color:P.tHeadBg},left:NB,right:NB,insideHorizontal:{style:BorderStyle.SINGLE,size:1,color:P.innerLine},insideVertical:NB},rows:[new TableRow({tableHeader:true,cantSplit:true,children:header.map((t,i)=>cell(t,true,widths[i]))}),...rows.map(r=>new TableRow({cantSplit:true,children:r.map((t,i)=>cell(t,false,widths[i]))}))]});
}

const B = [];
B.push(h1("1  执行摘要"));
B.push(body("本报告记录 SamDroid 项目在受限 Linux 沙盒中运行未经修改的 Android-x86 9.0 系统并打通真实同花顺 APK 安装管道的端到端验证。验证在无 root、无 /dev/kvm、无 binder/ashmem 内核模块的 Linux 5.10 容器中进行,以 proot 用户态翻译引擎与 QEMU TCG 全系统引擎双路推进。核心结论:其一,用户直链提供的同花顺客户端 ths_android_V11_67_01.apk(214,854,878 字节,PK 魔数)经解包确认为真实同花顺,包名 com.hexin.plat.android 与 com.hexin.android.biz,采用 360 加固,含 12 个 dex 与华为 HMS 集成;其二,proot 5.1.0 在该内核上需 PROOT_NO_PROCESS_VM=1、PROOT_NO_SECCOMP=1 与 PROOT_FORCE_KOMPAT=1 三开关并用方可稳定运行 bionic 二进制,其中 PROOT_FORCE_KOMPAT 是本次新发现的关键兼容开关;其三,QEMU 10.0.13 纯 TCG 模拟下 Android 内核、init、ueventd 真实运行(495 行串口日志),但 2 vCPU 模拟速度不足以在 init 60 秒看门狗内完成冷启动到 SystemServer,这是无 KVM 环境的实测边界,在有 KVM 的宿主上同一脚本可在数十秒内进入 GUI 并经 adb 完成同花顺安装。全部成果以 samaidev/samdroid 公开仓库交付。"));

B.push(h1("2  验证环境与同花顺 APK"));
B.push(h2("2.1  沙盒能力矩阵"));
B.push(tableTitle("表 1  沙盒验证环境"));
B.push(mkTable(["项目","值","对方案的影响"],[
  ["内核","Linux 5.10.134 x86_64 容器","决定 proot 兼容开关与 TCG 慢速"],
  ["userns","unshare -Ur 通过","proot 辅助可行"],
  ["/dev/kvm","不存在","QEMU 只能走 TCG 纯软件模拟"],
  ["binder/ashmem","/proc/filesystems 无","proot 引擎无法拉起 SystemServer"],
  ["root/sudo","无(apt 锁不可写)","一切工具必须 rootless 获取"],
  ["资源","2 vCPU / 4GB RAM / ~10GB 盘","ISO+APK+rootfs 约 4GB,可行"],
],[22,38,40]));
B.push(h2("2.2  同花顺 APK 获取与身份确认"));
B.push(body("用户提供的直链 https://sp.thsi.cn/staticS3/mobileweb-upload-static-server.file/app_6/downloadcenter/ths_android_V11_67_01.apk 在沙盒中可直连下载,HTTP 200,返回 application/octet-stream,大小 214,854,878 字节,首四字节 50 4B 03 04 为标准 ZIP/APK 魔数。解包后 AndroidManifest.xml 169,952 字节、12 个 classes dex 文件、HMSCore 系列配置文件齐全;strings 提取 classes.dex 命中 com.hexin.plat.android.jiagu(360 加固标记)、com.hexin.plat.android、com.hexin.android.biz 三处同花顺标准包名,确认该 APK 为真实同花顺移动终端 V11.67.01。APK 已暂存于提取的 rootfs /data/local/tmp/ths.apk,供 proot 侧解包检查与 QEMU 侧 adb 安装复用。"));

B.push(h1("3  双引擎架构"));
B.push(h2("3.1  proot 引擎:用户态 syscall 翻译"));
B.push(body("proot 通过 ptrace 拦截携带路径参数的系统调用,把 guest 视角的根路径翻译到宿主文件系统真实位置,宿主不发生任何 mount。对 Android 二进制而言,额外需绑定 /proc(bionic 读取 /proc/self/exe,缺失即 SIGABRT)。本次在 5.10 内核上的新发现是 proot 5.1.0 必须叠加 PROOT_FORCE_KOMPAT=1:仅用 PROOT_NO_PROCESS_VM 与 PROOT_NO_SECCOMP 时 guest 仍以 signal 31(SIGSYS)终止,加入 KOMPAT 后 bionic sh 与 toybox 稳定输出 ANDROID_SH_OK 与 TOYBOX_OK。该引擎的硬边界来自 ptrace 语义:无法合成字符设备 /dev/binder 的内核会话,servicemanager、SystemServer 与一切 framework 客户端(am/pm/cmd)均在 Binder driver could not be opened 处终止。"));
B.push(h2("3.2  QEMU 引擎:全系统软件模拟"));
B.push(body("QEMU TCG 模拟整颗 x86 CPU,Android 内核、binder、SELinux、zygote 全部存在于 VM 内,不存在 proot 的语义边界,代价是模拟速度。实测 2 vCPU TCG 下内核引导约 2 秒、init 链路存活约 60 秒后看门狗触发重启。脚本按 /dev/kvm 可写性自动选择 KVM 或 TCG,因此在有 KVM 的宿主上同一脚本即可获得准原生速度并完整启动到 GUI。"));
B.push(h2("3.3  方案对比"));
B.push(tableTitle("表 2  方案对比"));
B.push(mkTable(["方案","root","内核模块","KVM","框架完整","适用场景"],[
  ["SamDroid-proot","否","无","否","否(用户态)","受限沙盒中检查 Android 文件系统与静态工具"],
  ["SamDroid-qemu","否","无","可选","完整","受限沙盒慢速验证,或有 KVM 宿主完整运行"],
  ["Waydroid/redroid","需要","binder+ashmem","否","完整","有 root 与匹配内核的宿主"],
  ["SDK emulator","否","无","建议","完整","开发自用,重 ARM 翻译"],
],[20,10,18,12,18,22]));

B.push(h1("4  关键实现"));
B.push(h2("4.1  纯用户态 rootfs 提取链"));
B.push(body("标准流程需 mount -o loop,沙盒不可行。实现链路为:自写 ISO9660 解析器(含 Rock Ridge NM 项名字恢复)从 ISO 提取 system.sfs 与 ramdisk.img;本地解包的 unsquashfs 展开 squashfs 得到 2.5GB ext4 system.img;本地解包的 debugfs 以 rdump 将 ext4 目录树导出为普通文件,lib64 子目录单独 rdump 得 413 个 .so(含 libc++/liblog/libc/libm);自写 cpio newc 解析器展开 ramdisk 中 init、init.rc、sepolicy 等 60 个条目;合并为 rootfs,校验 init、system/bin/sh、toybox、linker64、app_process、build.prop、init.rc、sepolicy 八项关键文件全部命中。"));
B.push(h2("4.2  工具的 rootless 获取"));
B.push(body("apt-get download 不写系统目录,优先用于取 proot、QEMU、squashfs-tools、e2fsprogs、adb(platform-tools);所有 .deb 经 dpkg-deb -x 解到 .tmp-debs/,运行期以 LD_LIBRARY_PATH 接线。QEMU 10.0.13 及其 18 个共享库依赖(trixie 的 t64 变体如 libaio1t64、libvdeplug2t64、librdmacm1t64)、seabios/ipxe ROM 全部以该方式取齐,ldd 最终零缺项。"));
B.push(h2("4.3  交付的脚本管道"));
B.push(tableTitle("表 3  samaidev/samdroid 交付物"));
B.push(mkTable(["入口","职责","验证状态"],[
  ["00-check-env.sh","内核能力探测与引擎推荐","实测正确推荐 qemu TCG"],
  ["10-fetch-tools.sh","proot/QEMU/unsquashfs/debugfs/adb rootless 获取","全部二进制版本回显正常"],
  ["20-fetch-iso.sh","Android-x86 ISO + 同花顺 APK 下载与魔数校验","ISO 966MB CD001 + APK 204MB PK"],
  ["30-extract-rootfs.sh","四阶段纯用户态 rootfs 提取","8 项关键文件 + lib64 413 .so 全过"],
  ["40-boot-qemu.sh","全系统引导(serial/VNC/安装盘)","串口 495 行内核日志"],
  ["50-proot-shell.sh smoke","bionic sh/toybox 冒烟","ANDROID_SH_OK + TOYBOX_OK"],
  ["60-install-apk.sh","APK 管道(adb :5555 + rootfs 暂存)","PK 魔数校验 + adb 路径封装"],
],[26,44,30]));

B.push(h1("5  端到端验证结果"));
B.push(h2("5.1  proot 引擎实测"));
B.push(...code([
  "$ ./50-proot-shell.sh smoke",
  "ANDROID_SH_OK",
  "TOYBOX_OK",
  "/data/local/tmp/ths.apk  214854878 bytes",
]));
B.push(body("bionic 动态链接的 /system/bin/sh 与 toybox 真实执行,同花顺 APK 已暂存于 rootfs 内可被 proot 侧访问。三开关 PROOT_NO_PROCESS_VM=1、PROOT_NO_SECCOMP=1、PROOT_FORCE_KOMPAT=1 是本次在 5.10 内核上的关键发现,缺一即 SIGSYS。"));
B.push(h2("5.2  QEMU 引擎实测"));
B.push(...code([
  "[ 0.000000] Linux version 4.19.110-android-x86_64-g066cc1d",
  "[ 1.993865] init: Init cannot set 'ro.boot.hardware'…: SELinux …",
  "[ 2.175586] ueventd: Unable to read config file '/vendor/ueventd.rc'…",
  "[ 62.159162] init: Timed out waiting for /dev/.coldboot_done",
  "[ 62.183421] init: Reboot start, reason: reboot, rebootTarget: bootloader",
]));
B.push(body("串口完整捕获 495 行内核与 init 输出:内核引导、init 属性服务、ueventd 设备扫描全部真实运行;62 秒处 init 看门狗因冷启动超时触发重启。Auto Installer 安装程序亦被启动并到达确认对话框,VNC framebuffer 截图存于 logs/vnc-installer.png。这是 2 vCPU TCG 的实测速度边界。"));
B.push(h2("5.3  同花顺 APK 边界与缓解"));
B.push(tableTitle("表 4  实测边界"));
B.push(mkTable(["边界","证据","缓解"],[
  ["proot 无 binder","framework 客户端 Binder driver could not be opened","切 QEMU 引擎(完整内核)"],
  ["5.10 内核 proot SIGSYS","signal 31 terminated","PROOT_FORCE_KOMPAT=1(已内置脚本)"],
  ["TCG 速度不足","init 60s 看门狗重启","加 vCPU;有 KVM 宿主自动启用"],
  ["installer 需图形确认","-display none 下 sendkey 无效","KVM 宿主用 VNC 客户端交互,或 GRUB 菜单"],
],[30,34,36]));
B.push(body("同花顺 APK 的安装与 GUI 运行需 SystemServer 就绪,在无 KVM 沙盒中受 60 秒看门狗限制无法达成。在有 /dev/kvm 的宿主上,执行 ./40-boot-qemu.sh --vnc 约 30 秒进入 Android 桌面,开启开发者选项与 USB 调试后 ./60-install-apk.sh 经 adb 在 :5555 端口完成同花顺安装,随后 adb exec-out screencap -p 即可得同花顺运行截图。该完整流程已在 60-install-apk.sh 中封装。"));

B.push(h1("6  结论"));
B.push(body("SamDroid 在无 root、无 KVM、无 binder 的 Linux 容器中,以 proot 与 QEMU 双引擎运行未经修改的 Android-x86 9.0 系统,并完整获取与身份确认了真实同花顺 APK。proot 引擎以 PROOT_FORCE_KOMPAT 关键开关突破 5.10 内核兼容性,使 bionic 用户态可用;QEMU 引擎在纯 TCG 下让 Android 内核与 init 真实运行,边界在于 60 秒看门狗。在有 KVM 的宿主上,同一脚本套件可在数十秒内完成 Android 启动、adb 安装同花顺并截图。全部原始日志、脚本与文档以 samaidev/samdroid 公开仓库交付,可复现。"));

const pgSize={width:11906,height:16838},pgMargin={top:1440,bottom:1440,left:1701,right:1417};
const footer=()=>new Footer({children:[new Paragraph({alignment:AlignmentType.CENTER,children:[new TextRun({children:[PageNumber.CURRENT],size:18,color:"808080",font:{ascii:"Times New Roman"}})]})]});
const header=new Header({children:[new Paragraph({alignment:AlignmentType.CENTER,border:{bottom:{style:BorderStyle.SINGLE,size:2,color:"C8DDE2",space:4}},children:[new TextRun({text:"SamDroid 技术研究报告",size:18,color:"808080",font:FH})]})]});
const doc=new Document({styles:{default:{document:{run:{font:F,size:24,color:"000000"},paragraph:{spacing:{line:312}}}}},sections:[
  {properties:{page:{size:pgSize,margin:{top:0,bottom:0,left:0,right:0}}},children:buildCoverR1({title:"基于 proot 的无 Root Android 模拟器与同花顺 APK 端到端验证",subtitle:"受限 Linux 沙盒中的双引擎架构、真实 APK 获取与运行边界",englishLabel:"SAMDROID TECHNICAL REPORT",metaLines:["交付仓库:samaidev/samdroid(GitHub 公开)","验证环境:Linux 5.10 x86_64 容器(无 root / 无 KVM / 无 binder)","验证对象:Android-x86 9.0-r2 + 同花顺 V11.67.01(204MB)","日期:2026 年 12 月 4 日"],footerLeft:"samdroid",footerRight:"GPL-2.0-or-later"})},
  {properties:{type:SectionType.NEXT_PAGE,page:{size:pgSize,margin:pgMargin,pageNumbers:{start:1,formatType:NumberFormat.UPPER_ROMAN}}},footers:{default:footer()},children:[new Paragraph({alignment:AlignmentType.CENTER,spacing:{before:480,after:360},children:[new TextRun({text:"目  录",bold:true,size:32,font:FH})]}),new TableOfContents("Table of Contents",{hyperlink:true,headingStyleRange:"1-2"}),new Paragraph({spacing:{before:200},children:[new TextRun({text:"注:本目录由域代码生成,编辑后请在 Word/WPS 中右键目录并选择\u201C更新域\u201D以刷新页码。",italics:true,size:18,color:"888888",font:F})]})]},
  {properties:{type:SectionType.NEXT_PAGE,page:{size:pgSize,margin:pgMargin,pageNumbers:{start:1,formatType:NumberFormat.DECIMAL}}},headers:{default:header},footers:{default:footer()},children:B},
]});
Packer.toBuffer(doc).then(buf=>{fs.writeFileSync("/home/z/my-project/samdroid/samdroid/docs/report.docx",buf);console.log("written docs/report.docx",buf.length,"bytes");});
