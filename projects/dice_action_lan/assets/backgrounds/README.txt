背景图放这里
============

本文件夹已附带一套 CC0 公有领域油画（17 幅），覆盖全部 28 个场景键，
来源与授权详见 CREDITS.txt。开箱即有真画可看。

换图的三种办法
--------------
1) 文件名直接对齐键名，放进本文件夹即可：
       title.jpg    boss_malenia.jpg    event_merchant.png
2) 改同目录的 map.json（推荐，可用中文文件名，也可让多场景共用一张图）：
       { "title": "我的封面.png", "boss_malenia": "玛莲妮亚.jpg" }
   存盘即生效，不需重启客户端。
3) 在 levels.json 里给事件/Boss/楼层对象写 "background": "自定义键名"，
   再放同名文件。

支持格式：.png .jpg .jpeg .webp .bmp
建议尺寸：不小于 1280×720（自动等比缩放并居中裁切，不会变形）
文件名只要包含键名也会被采用，例如 boss_malenia_01.jpg

键名一览
--------
title                标题 / 连接界面
floor_1 ~ floor_5    每层的默认背景（进入该层时显示）
boss_malenia         遭遇「米凯拉的锋刃 · 玛莲妮亚」
boss_morgott         遭遇「赐福 · 蒙葛特」
boss_hoarah_loux     遭遇「战士 · 荷莱鲁」
boss_rennala         遭遇「满月女王 · 蕾娜菈」
boss_godrick_soldier 普通敌人：葛瑞克的士兵
boss_demihuman       普通敌人：亚人首领
boss_rotten_hound    普通敌人：腐败猎犬
boss_crystal_soldier 普通敌人：结晶士兵
boss_fire_monk       普通敌人：火焰修士
boss_snow_troll      普通敌人：雪原巨魔
event_merchant       事件「神秘商人」
event_grace_site     事件「赐福之地」
...（事件键名 = event_ + levels.json 里的事件 id）
final_phase_1        最终 Boss 第一阶段（拉达冈）
final_phase_2        最终 Boss 第二阶段（艾尔登之兽）
victory              通关
defeat               全队覆灭

关于素材来源
------------
官方游戏美术（封面、角色立绘、截图）与同人作品的版权都不属于你，
"不发布""没有商业价值"并不构成授权。请使用：
  - 你自己拍摄或绘制的图；
  - 明确允许使用（如 CC0、CC-BY）的素材；
  - 你已获得授权的图片。
没有放图的键名，游戏会用程序生成的景致代替，不影响游玩。