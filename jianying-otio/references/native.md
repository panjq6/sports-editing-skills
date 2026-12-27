# 原生导入与导出

仅在本机进行。参考[剪映开放平台](https://www.capcut.cn/pc/features/open-platform/)。把“后台”与“授权扣分”分别判断。只用自有本地素材、普通文字和基础功能，避免云端和智能增强；对计费不明的导入或导出同样先问。仅使用基础功能也不能保证未来版本不扣分。

## 导入

1. 确认剪映专业版支持官方 OTIOZ（旧环境测试版本 12.1.0；换机重新核实客户端、协议与系统支持）。读取 MCP 当前工具清单；已连接优先用宿主工具，未注入时可经官方 npm 服务的标准 MCP stdio 客户端调用同名工具，不访问私有端口。无法验证当前状态时不要盲发导入。若客户端未运行，注意 get_jianying_state 等会唤醒；未经允许不可因此抢焦点。
2. list_projects(kind=editor) 分页至 hasMore=false，临时记录现有 ID、更新时间和重名情况。get_jianying_state(kind=editor) 核对当前页面；有其他工程或未保存内容即停，不自动关窗或切换。使用新名称，不因重名覆盖或复用。
3. 导入会触发原生应用，无法保证后台时须先获得前台许可。仅从剪映首页发起。用本次校验过的本地包路径构造协议，核实 --print-uri 输出中 featureEntry 一次解码后的 sence=main、feature=import_otio、feature_context.otioz_url 为本次绝对路径。macOS 可用系统 open 的参数数组（不走 shell 拼接）：`["open","-a","/Applications/VideoFusion-macOS.app",uri]`。程序位置以本机为准。禁止 GUI 自动化。若用户只要求工程包，不执行此步。
4. 以 list_projects 回查唯一新增且同名的 editor 项目，锁定 projectId；无法确认时停止，绝不按“最新草稿”猜测，不重复导入。保留源文件，不调用 create_and_submit_task 或创建第二个空白工程。若需要打开新工程，用 open_project(kind=editor, projectId=新ID, preserveWindowLayout=true)，再确认 ready、projectId、预览尺寸、durationUs。保留布局不保证后台。
5. 原生编辑已有工程不能以新建冒充。若目标无法经 OTIO 准确修改，提出基于用户提供的源素材另建副本的方案；如确需 AI，先过积分授权门，不直接接管。

## 普通导出

- 只在明确要求成片或导出时，核对当前官方 export_video 工具说明与计费，已安装官方技能时同时阅读其 `references/preview-and-export.md`。仅交付 OTIOZ 时不导出。多轨参数为 projectId、唯一 requestId、confirmed=true、全新 title（无扩展名）、directory、format、resolution、frameRate。按工具当时 schema 与交付要求选择；confirmed 仅指同意这次普通导出，不是扣分授权。避免付费素材、云任务、增强或新购买。
- 先尝试支持的后台导出；若返回 project_switch_required，不盲目确认。先核对无其他项目未保存，且用户允许前台；仅打开目标后继续原请求。running 按 heartbeat 原参数和间隔跟踪；有错误、确认卡、登录、积分或权益门槛停下处理，未知结果只查原任务或目标文件。不要更换编号重交。
- 必须有完成回执和实际可读新文件。检查文件大小、编码、时长、帧率、音轨、关键切点和画面；可用本地解码抽帧核对，不主动播放、全屏或发布。再查旧项目 ID 和更新时间，说明未比对内容的限制。交付时标明哪些是原生输出，哪些是本地预览。
