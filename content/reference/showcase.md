# 官网与实例入口

[项目官网](https://orchpact.github.io/)展示工作流画布、[仓储环境监控设备交付](/docs/equipment-handover/)、CrewAI 团队执行和验收，项目教程和技术参考通过[文档](/docs/)发布。官网的源码和 GitHub Pages 构建由独立的[官网仓库](https://github.com/orchpact/orchpact.github.io)维护。

自托管实例的根路径 `/` 进入 `/admin/`。同一张登录页用于管理员和普通账号，登录后按账号权限打开工作台。登录页提供官网、文档和 GitHub 链接。原来的 `/about` 与 `/about/` 会转到官网。

修改官网请在官网仓库运行构建和链接检查。修改实例入口请在主仓库验证匿名访问、已有管理会话，以及桌面和手机上的登录表单。首次部署可参考[安装与登录教程](/docs/tutorials/install/)。
