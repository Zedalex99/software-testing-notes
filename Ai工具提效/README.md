#AI 工具提效 - 测试用例生成

本项目记录了我使用 AI Agent（Coze 扣子）辅助软件测试提效的实战过程。

#实践内容
Agent 搭建：创建“测试用例生成助手”，通过编写结构化 Prompt 赋予 AI 资深测试工程师人设。
规则约束：强制 AI 使用黑盒测试方法（等价类划分、边界值分析）提取测试点。
格式化输出：约束 AI 自动输出标准 Markdown 表格（包含用例编号、模块、前置条件、步骤、预期结果、优先级）。
实战效果：输入“用户登录功能（11位手机号，6-16位字母+数字密码）”需求，成功自动生成覆盖正常与异常场景的测试用例，大幅提升用例设计效率。

提示词：
<img width="1412" height="633" alt="image" src="https://github.com/user-attachments/assets/48260338-6cf5-482d-b908-e565426ade57" />

执行结果：
<img width="1055" height="636" alt="屏幕截图 2026-11-30 205322" src="https://github.com/user-attachments/assets/5ef31b25-ab3b-481a-9141-b693ad672c39" />
<img width="1004" height="616" alt="屏幕截图 2026-11-30 205333" src="https://github.com/user-attachments/assets/019c7e54-651f-4845-87f5-af9d3d227639" />
<img width="999" height="655" alt="屏幕截图 2026-11-30 205344" src="https://github.com/user-attachments/assets/aec873ca-4507-4521-9f15-a7372bd41b75" />
<img width="961" height="682" alt="屏幕截图 2026-11-30 205355" src="https://github.com/user-attachments/assets/808dca9b-b99b-473c-b2a5-b6d43c4be66f" />
<img width="985" height="653" alt="屏幕截图 2026-11-30 205415" src="https://github.com/user-attachments/assets/095474c8-7fd7-4586-b3fa-693047ebd609" />
<img width="1013" height="540" alt="屏幕截图 2026-11-30 205422" src="https://github.com/user-attachments/assets/68e03198-fb0d-4d67-a08a-c90c69aa2784" />


