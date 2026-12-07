# Emos API 文档

> 从 [Postman 公开集合](https://www.postman.com/somebyteorg/emos) (`api` collection) 提取。
> 集合最后更新: 2026-11-09T09:00:52.000Z

## 基础信息

- **正式服**       : `https://emos.best`
- **备用地址**     : `https://api.emos.best`（遇到 CF 403 时用）
- **测试服**       : `https://test.emos.best`
- **测试服 Token** : `11_test-token`
- **鉴权方式**     : Bearer Token
- **Token 获取**   : 访问主站获得「密钥」，格式 `xx_xxx`
- **快捷登录**     : `https://emos.best/#/sign?token=xxx_xxx`
- **请求头**       : `Authorization: Bearer <token>`

## 名词解释

| 缩写 | 全称             | 含义           |
|------|------------------|----------------|
| pn   | person           | 人物 ID        |
| vb   | video library    | 媒体库 ID      |
| vl   | video list       | 视频 ID        |
| vs   | video season     | 季 ID          |
| ve   | video episode    | 集 ID          |
| vp   | video part       | 片段 ID        |
| vm   | video media      | 具体资源 ID    |
| vt   | video subtitle   | 字幕 ID        |

---

## ⭐ 签到相关接口

### 签到

- **请求**: `PUT` `{{url}}/api/user/sign?content`
- **说明**: 执行签到。`content` 为可选 query 参数，"说点什么进行随机签到以获得更多萝卜"（最多 10 字符），留空也能签。
- **注意**:
  - **禁止接口轮询**，发现做封禁处理。
  - 如果是搞自动签到，**禁止选 0 点**。
  - 建议先调 `/api/user` 看 `sign` 字段，为 `null` 才签到（幂等判断）。

### 判断是否登录

- **请求**: `GET` `{{url}}/api/sign/check`
- **说明**: 校验当前 Bearer Token 是否有效。

### 基本信息

- **请求**: `GET` `{{url}}/api/user`
- **说明**: 获取用户完整信息。**`sign` 字段**：当天未签到时返回 `null`，可据此判断是否需要签到。
- **注意**:
  - `server_*` — 各服务端登录地址
  - `password` — 服的登录密码，根据 `must_otp` 联合判断是否为一次性密码
  - `telegram_bind_url` — TG 绑定地址，`null` 表示已绑定
  - `pseudonym` — 笔名
  - `roles` — 角色列表
  - `is_viewing` — 是否有观影权限
  - `is_show_empty` — 是否显示空媒体库
  - `is_can_upload` — 是否可以上传
  - `is_show_watch_default` — 是否显示片单默认
  - `size_upload` — 上传总量（字节）
  - `invite_remaining` — 可邀请人数
  - `slot_remaining` — 剩余片单卡槽数
  - `sign` — 签到信息，当天未签到返回 `null`

### 简略用户信息与可用萝卜

- **简略信息**: `GET` `{{url}}/api/user/base`
- **可用萝卜**: `GET` `{{url}}/api/carrot/current`

### 签到排行榜

- **请求**: `GET` `{{url}}/api/rank/sign`
- **说明**: 获取签到排行榜。

### 自动签到推荐流程

```
1. GET /api/sign/check          → 验证 token 有效
2. GET /api/user               → 检查 response.sign 是否为 null
3. 若 sign == null:
   PUT /api/user/sign?content=xxx  → 执行签到
   否则：今天已签，跳过
```

> 触发时间避开 0 点，每天只跑一次，不要轮询。

---

## 全部接口（按分组）

### 登录相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/link?uuid={{$randomUUID}}&name=测试登录&url=https://emos-link.local` | **link登录跳转** |
| | _Query: `uuid`_ | - |
| | _Query: `name`_ | - |
| | _Query: `url`_ | - |
| GET | `{{url}}/api/sign/check` | **判断是否登录** |

### 用户相关 / 我的服

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/user/server/videoHistory` | **视频服登录列表** |
| POST | `{{url}}/api/user/server/videoLogout` | **视频服登录退出** |

### 用户相关 / 统计 / 视频类

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/user/stats/video/history?dates[]=2026-08-02` | **观影记录** — 只可查今天之前的数据 |
| | _Query: `dates[]`_ | 包含的日期 |

### 用户相关 / 支付订阅

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/user/pay/subscribe/service?user_id=` | **服务商列表** |
| | _Query: `user_id`_ | 服务商用户ID |
| GET | `{{url}}/api/user/pay/subscribe/subscribe` | **订阅过的服务商列表** — `carrot_count` - `carrot_used` 是当前剩余的授信额度 可能为负数 / 服务商每次扣款后 都会更新 `carrot_used` |
| PUT | `{{url}}/api/user/pay/subscribe/change?pay_service_id=1000` | **更新订阅状态** |
| | _Query: `pay_service_id`_ | 服务商ID |
| POST | `{{url}}/api/user/pay/subscribe/quota?pay_service_id=1&quota=1` | **修改授信额度** |
| | _Query: `pay_service_id`_ | - |
| | _Query: `quota`_ | 当前授信额度 |

### 用户相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/user/base` | **简单的信息** |
| GET | `{{url}}/api/user` | **基本信息** — - `server_` 开头的为对应服的登录地址 / - `password` 服的登录密码 根据 `must_otp` 联合判断是否为一次性密码 / - `telegram_bind_url` tg绑定地址 `null` 标示已绑定 / - `pseudonym` 笔名 上传与邀请时候 显示的昵称 / - `roles` 角色列表 / - `is_viewing` 是否有观影权限 / - `is_show_empty` 是否显示空媒体库 / - `is_can_upload` 是否可以上传 / - `is_show_watch_default` 是否显示片单默认 / - `size_upload` 上传总量 字节 / - `invite_remaining` 可以邀请人数 / - `slot_remaining` 剩余片单卡槽数 / - `sign` 签到信息 当天未签到时返回为 `null` |
| PUT | `{{url}}/api/user/showEmpty` | **更改是否显示空媒体库** |
| PUT | `{{url}}/api/user/showAdult` | **更改是否显示成人内容** |
| GET | _（Postman 中未填写 URL）_ | **更改是否显示片单默认** |
| PUT | `{{url}}/api/user/pseudonym?name=张三` | **更新笔名** — 就像是 `up主` `化名` 等一样的东西 / 只对之后上传的生效 |
| | _Query: `name`_ | 新笔名 |
| PUT | `{{url}}/api/user/agreeUploadAgreement` | **同意上传协议** — 建议让用户在官网手动同意 |
| PUT | `{{url}}/api/user/sign?content` | **签到** — 禁止接口轮训 发现做封禁处理 / 如果是搞自动签到 禁止选0点 |
| | _Query: `content`_ | 说点什么进行随机签到以获得更多萝卜 |
| GET | `{{url}}/api/user/passwordTemporary` | **获取一次登录密码** — 只有当 `must_otp` 为 `true` 时才是临时密码 |
| PUT | `{{url}}/api/user/passwordReset?password=1212` | **重置永久登录密码** — 相关服软件中的登录密码 |
| | _Query: `password`_ | 新密码 |

### 邀请相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/invite` | **邀请用户** |
| GET | `{{url}}/api/invite/info` | **我的邀请信息** |
| GET | `{{url}}/api/invite/history?username&page_size&user_id&page&telegram_user_id` | **邀请历史** |
| | _Query: `username`_ | 根据用户名搜索 |
| | _Query: `page_size`_ | - |
| | _Query: `user_id`_ | 根据用户ID搜索 |
| | _Query: `page`_ | - |
| | _Query: `telegram_user_id`_ | 根据tgid搜索 |
| POST | `{{url}}/api/invite/revoke` | **撤销邀请** |
| POST | `{{url}}/api/invite/exit` | **退出邀请** — 退出后需要重新找人邀请 |
| POST | `{{url}}/api/invite/emps` | **邀请用户进入emps** |
| PUT | `{{url}}/api/invite/remark` | **修改邀请备注** |
| GET | `{{url}}/api/invite/tree` | **tree** — 服务端缓存1h 可以考虑本地缓存1day / 根节点名称为 `emos` |

### 上传相关 / 视频

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/upload/video/recognize?file_name=长风渡.2023.S01E02.第2集.2160p.WEB-DL.EDR.H.265.mp4&provider=binary` | **通过文件名识别视频** |
| | _Query: `file_name`_ | 文件名 |
| | _Query: `provider`_ | 识别服务提供者 |
| GET | `{{url}}/api/upload/video/base?item_type=vl&item_id=3` | **获取基本信息** |
| | _Query: `item_type`_ | - |
| | _Query: `item_id`_ | - |
| POST | `{{url}}/api/upload/video/save` | **保存上传结果** |
| POST | `{{url}}/api/upload/video/saveInternal` | **内部入库** — 需申请使用 接口于 261018 因麻佬服务到期废弃 |

### 上传相关 / 字幕

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/upload/subtitle/save` | **保存上传结果** |

### 上传相关 / 图片

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/upload/image/list?name=&date=` | **上传列表** |
| | _Query: `name`_ | 通过文件名查询 |
| | _Query: `date`_ | 通过上传日期查询 Y-m-d |
| DELETE | `{{url}}/api/upload/image/delete?file_id=EzqvM34pPRge` | **删除图片** |
| | _Query: `file_id`_ | - |

### 上传相关 / 音乐

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/upload/music/save` | **保存上传结果** |
| POST | `{{url}}/api/upload/music/saveHeadless` | **保存为群星版本** — 有时候 `todb` 添加过于麻烦 / 则可以再这里将他保存为 `群星` 的版本 / 虽然不建议这么做 |

### 上传相关 / 分片上传

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/upload/multipart/{{file_id}}/presign` | **获取分片上传凭证** — 只支持获取一小时内的文件上传凭证 / 获取到的上传凭证有效期是1天 / 不可重复获取 |
| PUT | `https://emos.local/xxxx` | **客户端上传分片** |
| POST | `{{url}}/api/upload/multipart/{{file_id}}/complete` | **分片合并** |
| DELETE | `{{url}}/api/upload/multipart/{{file_id}}/abort` | **取消上传** |

### 上传相关 / 储存

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/upload/store/disk` | **可用储存列表** |
| GET | `{{url}}/api/upload/store/file?path_type=local_emos_1` | **暂存区文件** |
| | _Query: `path_type`_ | - |
| POST | `{{url}}/api/upload/store/archive` | **暂存区文件入库** |

### 上传相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/upload/getUploadToken` | **获取上传token** |

### 视频相关 / 资源相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/video/media/list?video_list_id=1000&video_season_id=&video_episode_id=&video_part_id&include_metadata=&include_delete` | **获取资源列表** — 参数中 查什么穿什么 |
| | _Query: `video_list_id`_ | 视频ID |
| | _Query: `video_season_id`_ | 季ID |
| | _Query: `video_episode_id`_ | 集ID |
| | _Query: `video_part_id`_ | 分段ID |
| | _Query: `include_metadata`_ | 包含元数据 |
| | _Query: `include_delete`_ | 包含已删除的资源 |
| GET | `{{url}}/api/video/media/listAll?media_id=&user_id=&only_delete=&include_metadata=` | **获取资源列表 分页** |
| | _Query: `media_id`_ | 资源ID |
| | _Query: `user_id`_ | 上传用户 |
| | _Query: `status`_ | 状态 |
| | _Query: `only_delete`_ | 仅查询已删除 |
| | _Query: `include_metadata`_ | 包含元数据 |
| DELETE | `{{url}}/api/video/media/delete` | **删除资源** |
| PUT | `{{url}}/api/video/media/restore` | **恢复资源** — 只可恢复 `is_can_restore` 为 `true` 的 |
| PUT | `{{url}}/api/video/media/move?media_id=YLgw45W2Jk1V&item_type=ve&item_id=3` | **移动资源** |
| | _Query: `media_id`_ | - |
| | _Query: `item_type`_ | - |
| | _Query: `item_id`_ | - |
| PUT | `{{url}}/api/video/media/rename?media_id=YLgw45W2Jk1V&name=4k HDR` | **重命名资源** |
| | _Query: `media_id`_ | - |
| | _Query: `name`_ | - |
| GET | `{{url}}/api/video/media/playUrl?media_id=YLgw45W2Jk1V` | **获取播放地址** — 第三方播放使用 每次`-1`萝卜 / 获取后 可以缓存10分钟 |
| | _Query: `media_id`_ | - |
| PUT | `{{url}}/api/video/media/syncMetadata?media_id=YLgw45W2Jk1V` | **重新同步metadata** — 针对无 metadata 的视频信息重新触发同步 / 点击后预计3分钟同步完成 |
| | _Query: `media_id`_ | - |

### 视频相关 / 字幕相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/video/subtitle/list?video_list_id=1&video_episode_id=1&video_part_id&media_id` | **获取字幕列表** — 参数中 查什么穿什么 |
| | _Query: `video_list_id`_ | 视频id |
| | _Query: `video_episode_id`_ | 集ID |
| | _Query: `video_part_id`_ | 分段ID |
| | _Query: `media_id`_ | 资源ID |
| DELETE | `{{url}}/api/video/subtitle/delete` | **删除字幕** |
| PUT | `{{url}}/api/video/subtitle/rename?subtitle_id=Bpvx8YxPoVdQ&title=简中` | **重命名字幕** |
| | _Query: `subtitle_id`_ | - |
| | _Query: `title`_ | - |

### 视频相关 / 观影记录

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/video/record/request?user_id` | **请求数** — 只可查询近一周的 / 带有 `admin` 角色的可以查全局 |
| | _Query: `user_id`_ | 对方用户id 传递的话则查对方 |
| GET | `{{url}}/api/video/record/list` | **观影历史** — 只会显示回传超过10s的视频 |
| PUT | `{{url}}/api/video/record/change?mode=delete&type=vl&id=1000` | **更新记录** — 这个视频的 就是 vl 用 video_id / 如果是某季 就是 vs 用 video_season_id / 如果是某集 就是 ve 用 video_episode_id |
| | _Query: `mode`_ | 更新类型 delete 删除 complete 标记为完成 |
| | _Query: `type`_ | 视频类型 对这个类下所有视频生效 |
| | _Query: `id`_ | 对应的类ID |

### 视频相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| PATCH | `{{url}}/api/video/sync?tmdb_id=&todb_id=1000` | **同步视频信息** — 从 `todb` 平台同步视频信息 / 异步执行 约一分钟同步完成 / 返回的数组是查询到待同步的内容 如果为空 提示他在todb平台先添加数据 |
| | _Query: `tmdb_id`_ | 与 todb 二选一 |
| | _Query: `todb_id`_ | 与 tmdb 二选一  都存在以这个为准 |
| GET | `{{url}}/api/video/tree?type&title&tmdb_id=63247&todb_id&video_id` | **搜索获取目录树** — # 视频类型 `type` / - `tv` 电视 / - `movie` 电影 |
| | _Query: `type`_ | 类别 |
| | _Query: `title`_ | 名称 |
| | _Query: `tmdb_id`_ | - |
| | _Query: `todb_id`_ | - |
| | _Query: `video_id`_ | 视频ID |
| GET | `{{url}}/api/video/getVideoId?video_id_type=tmdb&video_id_value=1600&season_number=&episode_number=&tmdb_type=` | **获取视频标识id** |
| | _Query: `video_id_type`_ | 视频id类型 |
| | _Query: `video_id_value`_ | 视频id值 |
| | _Query: `season_number`_ | 具体的季数 |
| | _Query: `episode_number`_ | 集体的集数 |
| | _Query: `tmdb_type`_ | tmdb会有id重叠情况 如果视频id类型为tmdb 建议传此字段 |
| GET | `{{url}}/api/video/list?tmdb_id=&todb_id&video_id=&type&title&only_delete&with_media&page&page_size` | **视频列表** |
| | _Query: `tmdb_id`_ | - |
| | _Query: `todb_id`_ | - |
| | _Query: `video_id`_ | - |
| | _Query: `type`_ | 视频类型 |
| | _Query: `title`_ | 视频标题 |
| | _Query: `only_delete`_ | 是否仅查询已删除 |
| | _Query: `with_media`_ | 仅查询有视频的资源 true 是 flase否 null全部 |
| | _Query: `page`_ | - |
| | _Query: `page_size`_ | - |
| GET | `{{url}}/api/video/search?last_id&tmdb_id=&todb_id&video_id=&type&title&with_genre=&sort_by&page&page_size` | **视频搜索 接口轮询用** |
| | _Query: `last_id`_ | 上条视频ID |
| | _Query: `tmdb_id`_ | - |
| | _Query: `todb_id`_ | - |
| | _Query: `video_id`_ | - |
| | _Query: `type`_ | 视频类型 |
| | _Query: `title`_ | - |
| | _Query: `with_genre`_ | 是否包含类型 |
| | _Query: `sort_by`_ | 排序方式 |
| | _Query: `page`_ | - |
| | _Query: `page_size`_ | - |
| PUT | `{{url}}/api/video/{{video_id}}/delete` | **删除/恢复视频** |
| GET | `{{url}}/api/video/{{video_id}}/season` | **获取季列表** |
| GET | `{{url}}/api/video/{{video_id}}/episode?season_number&with_seek=1&with_seek_is_request=1` | **获取集列表** |
| | _Query: `season_number`_ | 季id 空则查全部 |
| | _Query: `with_seek`_ | 是否包含认领信息 |
| | _Query: `with_seek_is_request`_ | 是否包含是否点播信息 |
| GET | `{{url}}/api/video/persons?video_list_id={{video_id}}&video_season_id=&video_episode_id` | **获取演员列表** — # gender 性别 / - `unknow` 未知 / - `male` 男 / - `female` 女 / - `other` 其他 |
| | _Query: `video_list_id`_ | 视频ID 必传 |
| | _Query: `video_season_id`_ | 传入则查询当前季 |
| | _Query: `video_episode_id`_ | 传入则查询当前集 |

### 片单相关 / 视频类

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/watch/{{watch_id}}/video?video_title=` | **片单视频列表** |
| | _Query: `video_title`_ | 视频标题搜索 |
| GET | `{{url}}/api/watch/{{watch_id}}/video/search?title=权力的游戏&type` | **搜索未加入片单的视频** |
| | _Query: `title`_ | 视频名称 |
| | _Query: `type`_ | 视频类型 |
| POST | `{{url}}/api/watch/{{watch_id}}/video/{{video_id}}` | **更新片单内视频** |
| DELETE | `{{url}}/api/watch/{{watch_id}}/video/{{video_id}}` | **删除片单内视频** |
| DELETE | `{{url}}/api/watch/{{watch_id}}/video/empty` | **清空片单内视频** — 返回内容为 已删除视频总数 |
| POST | `{{url}}/api/watch/{{watch_id}}/video/update` | **批量设置片单内视频** — 最大支持 `1000` 个视频 / 每次提交时会重置当前片单的视频 / 外部接口使用 一次性更新片单内视频 / 请先联系官方确定您添加的内容是否与现有的动态片单产生冲突 / 返回值为设置成功的数据 |

### 片单相关 / 音乐类

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/watch/{{watch_id}}/music?song_title=` | **歌单歌曲列表** |
| | _Query: `song_title`_ | - |
| GET | `{{url}}/api/watch/{{watch_id}}/music/search?song_title=` | **搜索未加入歌单的歌曲** |
| | _Query: `song_title`_ | - |
| POST | `{{url}}/api/watch/{{watch_id}}/music/{{music_song_id}}` | **更新歌单内歌曲** |
| DELETE | `{{url}}/api/watch/{{watch_id}}/music/{{music_song_id}}` | **删除歌单内歌曲** |
| DELETE | `{{url}}/api/watch/{{watch_id}}/music/empty` | **清空歌单内歌曲** |

### 片单相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/watch/slot` | **兑换新卡槽** |
| GET | `{{url}}/api/watch?watch_id&type&name=&author_id=&author_username=&is_public=&is_self=&is_subscribe=` | **列表** — - `maintainers` 维护者 / - `author` 作者信息 官方片单会为 `null` / - `is_self` 是否自己创建的 / - `is_edit_video` 是否有权限编辑视频列表 / - `is_subscribe` 是否订阅 |
| | _Query: `watch_id`_ | 片单ID |
| | _Query: `type`_ | 片单类型 |
| | _Query: `name`_ | 片单名称 |
| | _Query: `author_id`_ | 作者ID |
| | _Query: `author_username`_ | 作者用户名 采用左匹配模式 |
| | _Query: `is_public`_ | 是否公开 |
| | _Query: `is_self`_ | 是否自己的 |
| | _Query: `is_subscribe`_ | 是否订阅 |
| POST | `{{url}}/api/watch` | **新增或修改** |
| PUT | `{{url}}/api/watch/{{watch_id}}/maintainer` | **更新维护者** — 所有维护者 只对片单中的视频有操作权限 |
| DELETE | `{{url}}/api/watch/{{watch_id}}` | **删除** |
| PUT | `{{url}}/api/watch/{{watch_id}}/sort?sort=80` | **对已订阅片单排序** — 类似于 媒体库排序 |
| | _Query: `sort`_ | - |
| PUT | `{{url}}/api/watch/{{watch_id}}/show` | **切换已订阅片单是否可见** — 类似于 媒体库隐藏 |
| GET | `{{url}}/api/watch/{{watch_id}}/user` | **查看已订阅用户** |
| PUT | `{{url}}/api/watch/{{watch_id}}/subscribe?sort` | **订阅/取消订阅** |
| | _Query: `sort`_ | 排序 在订阅时生效 |
| PUT | `{{url}}/api/watch/{{watch_id}}/dynamic` | **设置为动态抓取片单** — 接口为同步调用 将会去目标地址执行抓取 |

### 反代相关 / 线路相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/proxy/line/serverTypes` | **服务器类型** |
| GET | `{{url}}/api/proxy/line?only_self` | **线路列表** |
| | _Query: `only_self`_ | 是否只查询自己添加的 |
| | _Query: `server_types[]`_ | 线路类型 空则查全部 |
| POST | `{{url}}/api/proxy/line` | **添加线路** |
| DELETE | `{{url}}/api/proxy/line?id=1` | **删除线路** |
| | _Query: `id`_ | 线路ID |

### 求片相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/seek` | **求片列表** |
| GET | `{{url}}/api/seek/poll?last_id=&page_size=10` | **最新求片 接口轮询用** — 只会显示未认领的片 |
| | _Query: `last_id`_ | 上次id |
| | _Query: `page_size`_ | 返回条数 |
| PUT | `{{url}}/api/seek/apply?item_type=vl&item_id=1003` | **求片/取消求片** |
| | _Query: `item_type`_ | - |
| | _Query: `item_id`_ | - |
| GET | `{{url}}/api/seek/query?seek_id=1` | **查询认领信息** |
| | _Query: `seek_id`_ | 求片ID |
| GET | `{{url}}/api/seek/history?seek_id=1&video_list_id=&video_season_id&video_episode_id` | **查询求片历史** — 为合并查询关系 使用时必须传一个 |
| | _Query: `seek_id`_ | 求片id |
| | _Query: `video_list_id`_ | 视频ID |
| | _Query: `video_season_id`_ | 视频季ID |
| | _Query: `video_episode_id`_ | 视频集ID |
| PUT | `{{url}}/api/seek/claim` | **认领/取消认领** |
| PUT | `{{url}}/api/seek/urge` | **催上片** |

### 榜单相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/rank/carrot` | **萝卜排行榜** — 前30条数据 10分钟缓存时间 |
| GET | `{{url}}/api/rank/upload` | **上传量排行榜** — 前30条数据 10分钟缓存时间 单位 字节 |
| GET | `{{url}}/api/rank/userVideoRecordPlaying` | **正在播放** — 数据为最近3分钟正在看的人 / - `play_speed` 播放速度 10 就是1倍数 20就是2倍数 |
| GET | `{{url}}/api/rank/userLiveRecordPlaying` | **正在播放-live** — 数据为最近3分钟正在看的人 / - `provider_pseudonym` 资源提供者 / - `play_durations` 持续播放时长 秒 |
| GET | `{{url}}/api/rank/sign` | **签到排行榜** |

### 萝卜相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/carrot/current` | **可用萝卜** |
| GET | `{{url}}/api/carrot/history?type=&user_id=` | **变化记录** — # `type` 类型 / - `earn` 获取 / - `cost` 使用 / # `expired_at` 过期时间 |
| | _Query: `type`_ | 类型 |
| | _Query: `user_id`_ | 对方用户id 传递的话则查对方 |
| PUT | `{{url}}/api/carrot/transfer` | **转赠** |

### 直播相关 / 列表相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/live/list?library_id=100&code&title` | **列表** |
| | _Query: `library_id`_ | 直播的媒体库id |
| | _Query: `code`_ | 直播列表的唯一编码 官方源存在 |
| | _Query: `title`_ | 直播列表 按照标题搜索 |
| POST | `{{url}}/api/live/list` | **新增或编辑** — 如果存在 `code` 则为官方源 除图片外均可修改 / 返回值为 已添加的总数 |
| DELETE | `{{url}}/api/live/list/{{live_list_id}}` | **删除** — 不可删除官方的直播 |

### 直播相关 / 资源相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/live/media?live_list_id={{live_list_id}}` | **媒体列表** — # `status` 值 系统内部用到 用户无法更改 / - `normal` 正常 / - `error` 错误 / # `path_type` 目前固定为 `m3u8` |
| | _Query: `live_list_id`_ | 直播的媒体库id |
| POST | `{{url}}/api/live/media` | **新增直播源** |
| DELETE | `{{url}}/api/live/media/{{live_media_id}}` | **删除直播源** |
| POST | `{{url}}/api/live/media/update` | **批量更新直播源** — 外部接口用 |

### 直播相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/live/library` | **媒体库** |

### 支付相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/pay/apply` | **申请成为服务商** |
| GET | `{{url}}/api/pay/base` | **服务商信息** — - `total_revenue` 总收入 / - `total_expenditure` 总支出 / - `status` 审核状态 / - `review` 审核中 / - `pass` 通过 |
| POST | `{{url}}/api/pay/update` | **更新服务商信息** — 只有审核通过的可以更改 |
| POST | `{{url}}/api/pay/transfer` | **转账给用户** — 类似于提现 退款等 / 费率为千6 / - `deduct` 消耗萝卜 / - `carrot` 剩余萝卜 |
| POST | `{{url}}/api/pay/create` | **创建订单** — 在网页支付时候可以手动将 `return_url` 拼接到地址后面 / 如 `https://emos.best/pay/20260215153614-pay-eA2rq?return_url=http://emos.local/to` / 支付成功将会带订单号跳到此地址 `http://emos.local/to?no=20260215153614-pay-eA2rq` |
| GET | `{{url}}/api/pay/query?no=20260215153614-pay-eA2rq` | **查询订单** — 订单从生成到最终状态时间为10分钟 |
| | _Query: `no`_ | - |
| PUT | `{{url}}/api/pay/close?no=20260215153614-pay-eA2rq` | **关闭订单** — 只有首次会关闭成功 |
| | _Query: `no`_ | - |
| POST | `{{url}}/api/pay/testNotify` | **测试回调** |
| GET | `{{url}}/api/pay/getUserCarrot?user_id=ewd3n7ex8s` | **查询用户可用萝卜** |
| | _Query: `user_id`_ | - |
| GET | `{{url}}/api/pay/getUserInfo?user_id=eXD3VD3Y1s&username=&telegram_user_id=` | **查询用户信息** — 参数中 任意存在一个即可 |
| | _Query: `user_id`_ | - |
| | _Query: `username`_ | - |
| | _Query: `telegram_user_id`_ | - |
| POST | `{{url}}/api/pay/sendNotifyEmail` | **给用户发送邮件通知** |
| GET | `{{url}}/api/pay/getUserSign?user_id=eXD3VD3Y1s` | **查询用户签到信息** |
| | _Query: `user_id`_ | - |
| GET | `{{url}}/api/pay/getUserSubscribe?user_id=eXD3VD3Y1s` | **查询用户订阅信息** — - `is_enable` 是否对服务商开启了订阅 / - `carrot_count` 用户开启的总额度 / - `carrot_used` 已使用的额度 |
| | _Query: `user_id`_ | - |
| POST | `{{url}}/api/pay/paymentUserSubscribe` | **对订阅的用户进行扣款** |

### 商城相关 / 商户

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/shop/seller/base?seller_id` | **基本信息** — 商户状态 / - `default` 默认 / - `examine` 审核中 / - `pass` 通过 / - `disable` 禁用 |
| | _Query: `seller_id`_ | 如果查自己为空即可 |
| POST | `{{url}}/api/shop/seller/update` | **更新信息** |
| POST | `{{url}}/api/shop/seller/apply` | **申请成为商户** |

### 商城相关 / 分类

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/shop/category/list?seller_id=1000` | **列表** |
| | _Query: `seller_id`_ | - |
| POST | `{{url}}/api/shop/category/create` | **新增** |
| DELETE | `{{url}}/api/shop/category/delete?category_id=1000` | **删除** |
| | _Query: `category_id`_ | - |
| PUT | `{{url}}/api/shop/category/sort` | **修改排序** |

### 商城相关 / 商品

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/shop/product/list?seller_id=1000&category_id=1000&name&sort_by=sort&sort_order=asc&is_up=1` | **商品列表** |
| | _Query: `seller_id`_ | - |
| | _Query: `category_id`_ | - |
| | _Query: `name`_ | 商品名 |
| | _Query: `sort_by`_ | 排序字段 |
| | _Query: `sort_order`_ | 排序方式 |
| | _Query: `is_up`_ | 是否上架 |
| GET | `{{url}}/api/shop/product/info?product_id=1000` | **商品详情** |
| | _Query: `product_id`_ | - |
| POST | `{{url}}/api/shop/product/createOrUpdate` | **新增或编辑商品** |
| DELETE | `{{url}}/api/shop/product/delete?product_id=1000` | **删除商品** |
| | _Query: `product_id`_ | - |
| PUT | `{{url}}/api/shop/product/category?product_id=1000&category_id=1000` | **修改分类** |
| | _Query: `product_id`_ | - |
| | _Query: `category_id`_ | - |
| PUT | `{{url}}/api/shop/product/sort?product_id=1000&sort=80` | **修改排序** |
| | _Query: `product_id`_ | - |
| | _Query: `sort`_ | - |
| PUT | `{{url}}/api/shop/product/up?product_id=1000` | **上下架** |
| | _Query: `product_id`_ | - |

### 商城相关 / 订单 / 用户层面

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/shop/order/user/create` | **下单** |
| POST | `{{url}}/api/shop/order/user/pay` | **支付** |
| GET | `{{url}}/api/shop/order/user/list?seller_id&product_id&order_title&order_no&is_pay&is_delivery` | **订单列表** |
| | _Query: `seller_id`_ | - |
| | _Query: `product_id`_ | - |
| | _Query: `order_title`_ | - |
| | _Query: `order_no`_ | 订单号 |
| | _Query: `is_pay`_ | 是否支付 null为全部 |
| | _Query: `is_delivery`_ | 是否发货 null为全部 |
| PUT | `{{url}}/api/shop/order/user/urge` | **催发货** |
| POST | `{{url}}/api/shop/order/user/close` | **关闭订单** |
| DELETE | `{{url}}/api/shop/order/user/order?order_no=20260331012556shopgtRev` | **删除订单** |
| | _Query: `order_no`_ | - |

### 商城相关 / 订单 / 商户层面

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/shop/order/shop/order?user_id&order_no&order_title&is_pay&is_delivery&product_id` | **订单列表** |
| | _Query: `user_id`_ | - |
| | _Query: `order_no`_ | - |
| | _Query: `order_title`_ | - |
| | _Query: `is_pay`_ | - |
| | _Query: `is_delivery`_ | - |
| | _Query: `product_id`_ | - |
| PUT | `{{url}}/api/shop/order/shop/delivery` | **更新发货状态** |
| POST | `{{url}}/api/shop/order/shop/remark` | **更新备注** |
| DELETE | `{{url}}/api/shop/order/shop/order?order_no=20260331012556shopgtRev` | **删除订单** |
| | _Query: `order_no`_ | - |

### 红包相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/redPacket/create` | **发红包** — 封面图相同的话 建议把 `file_id` 保存起来 |
| GET | `{{url}}/api/redPacket/receive?red_packet_id=BLJg3EDpYAno` | **红包领取记录** |
| | _Query: `red_packet_id`_ | - |
| POST | `{{url}}/api/redPacket/createTelegramHtml` | **在 telegram 发 html 格式红包** — telegram 可用 html 标签列表 / https://core.telegram.org/bots/api#rich-html-style / 图片视频等 均采用外链 https 类型地址 端口不支持自定义 / 如果发送失败 会吞红包 等待有效期结束会自动退款 / 其余参数和 发红包相同 |

### Telegram相关 / 投票

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/telegram/vote/create` | **创建投票** |
| GET | `{{url}}/api/telegram/vote/result?vote_id=4` | **查看投票结果** — 只可以查看已结束的投票 |
| | _Query: `vote_id`_ | - |

### 抽奖相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/lottery/create` | **创建抽奖** |
| GET | `{{url}}/api/lottery/win?lottery_id=4zwLEpq8P2r1` | **查看中奖列表** |
| | _Query: `lottery_id`_ | - |
| PUT | `{{url}}/api/lottery/cancel?lottery_id=4zwLEpq8P2r1` | **取消抽奖** |
| | _Query: `lottery_id`_ | - |
| PUT | `{{url}}/api/lottery/stop?lottery_id=4zwLEpq8P2r1` | **手动开奖** |
| | _Query: `lottery_id`_ | - |

### 封禁相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/ban/list` | **封禁列表** — 只显示最近一周的数据 / 如果不在此列表 可直接调用解封接口解封 |
| PUT | `{{url}}/api/ban/change?type=disable&user_id=e0E4MKO96s&reason=原因啊` | **更新状态** |
| | _Query: `type`_ | 类型 disable 封禁 unblock 解禁 |
| | _Query: `user_id`_ | 用户ID |
| | _Query: `reason`_ | 封禁或解禁原因 |

### 音乐相关(于261114停用) / 其他

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| PUT | `{{url}}/api/music/favorite?type=mp&value=1000` | **收藏/取消收藏** — 支持 `歌手` `音乐` `专辑` |
| | _Query: `type`_ | 类型 |
| | _Query: `value`_ | - |
| PUT | `{{url}}/api/music/rating?type=mp&value=1000&rating=1` | **评分** |
| | _Query: `type`_ | 类型 |
| | _Query: `value`_ | 关联的id |
| | _Query: `rating`_ | 5分制 整数 传null则删除评分 |
| PATCH | `{{url}}/api/music/sync?type=mp&value=1001` | **从todb同步数据** — 同步专辑时会自动同步专辑下所属音乐 / 建议以专辑的维度去同步 |
| | _Query: `type`_ | 类型 |
| | _Query: `value`_ | 对应的ID |
| PATCH | `{{url}}/api/music/syncSpotifyArtist` | **用spotify歌手去todb同步数据** |

### 音乐相关(于261114停用) / 歌手

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/music/person/list?person_id&name` | **歌手列表** |
| | _Query: `person_id`_ | - |
| | _Query: `name`_ | - |
| GET | _（Postman 中未填写 URL）_ | **歌手详情** |

### 音乐相关(于261114停用) / 音乐 / 歌词

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/music/song/{{music_song_id}}/lyric/list` | **歌词列表** |
| POST | `{{url}}/api/music/song/{{music_song_id}}/lyric/create` | **创建歌词** |
| DELETE | `{{url}}/api/music/song/{{music_song_id}}/lyric/delete?lyric_id=1` | **删除歌词** |
| | _Query: `lyric_id`_ | - |

### 音乐相关(于261114停用) / 音乐 / 资源

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/music/song/{{music_song_id}}/media/list` | **资源列表** |
| DELETE | `{{url}}/api/music/song/{{music_song_id}}/media/delete?media_id=x7zw5keew8r6&reason` | **删除资源** |
| | _Query: `media_id`_ | - |
| | _Query: `reason`_ | 删除原因 删除别人资源时必填 |
| GET | `{{url}}/api/music/song/{{music_song_id}}/media/playUrl?media_id=ymqnzjo29z80` | **获取播放地址** |
| | _Query: `media_id`_ | - |
| PUT | `{{url}}/api/music/song/{{music_song_id}}/media/move?media_id=ymqnzjo29z80` | **移动资源** — 将资源移动到当前歌曲下 / 这里的 `music_song_id` 是目标歌曲ID |
| | _Query: `media_id`_ | - |

### 音乐相关(于261114停用) / 音乐

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/music/song/search?name&has_media&person_id_artist&person_name_artist&is_headless` | **音乐搜索** |
| | _Query: `name`_ | - |
| | _Query: `has_media`_ | - |
| | _Query: `person_id_artist`_ | - |
| | _Query: `person_name_artist`_ | - |
| | _Query: `is_headless`_ | 是否为群星歌曲 |
| GET | `{{url}}/api/music/song/list?song_id&name&has_media&is_favorite=&is_rating&album_id=&person_id_artist=&person_name_artist&is_headless` | **音乐列表** |
| | _Query: `song_id`_ | 音乐ID |
| | _Query: `name`_ | 音乐名称 |
| | _Query: `has_media`_ | 是否存在资源 |
| | _Query: `is_favorite`_ | 仅展示收藏的 |
| | _Query: `is_rating`_ | 仅展示自己评分的 |
| | _Query: `album_id`_ | 专辑ID |
| | _Query: `person_id_artist`_ | 歌手id |
| | _Query: `person_name_artist`_ | 歌手姓名 |
| | _Query: `is_headless`_ | - |
| PUT | `{{url}}/api/music/song/{{music_song_id}}/updateVideoId?video_id={{video_id}}` | **更新关联的视频ID** — 类似于 `MV` |
| | _Query: `video_id`_ | 视频ID |
| DELETE | `{{url}}/api/music/song/{{music_song_id}}/delete` | **删除音乐** — 只有管理可以删除群星的版本 如果是用户的话 删除自己的资源时会顺带删除歌曲 |
| POST | `{{url}}/api/music/song/batchHashExist` | **通过hash批量判断资源是否存在** — 采用 `sha256` 验证 需要转为小写 |

### 音乐相关(于261114停用) / 专辑

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/music/album/list?album_id&name&has_media&is_favorite&is_rating&person_id_artist&person_name_artist` | **专辑列表** |
| | _Query: `album_id`_ | - |
| | _Query: `name`_ | - |
| | _Query: `has_media`_ | - |
| | _Query: `is_favorite`_ | - |
| | _Query: `is_rating`_ | - |
| | _Query: `person_id_artist`_ | - |
| | _Query: `person_name_artist`_ | - |
| PUT | `{{url}}/api/music/album/{{music_alumb_id}}/updateVideoId?video_id={{video_id}}` | **更新关联的视频ID** |
| | _Query: `video_id`_ | - |

### 影院相关

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| GET | `{{url}}/api/reel/rand` | **随机影片** |
| GET | `{{url}}/api/reel/info/{{forge_reel_uuid}}` | **影片信息** |
| POST | `{{url}}/api/reel/create` | **添加影片** |
| GET | `{{url}}/api/reel/media?video_list_id={{video_id}}&season_number=1&episode_number&part_number` | **媒体列表** |
| | _Query: `video_list_id`_ | - |
| | _Query: `season_number`_ | - |
| | _Query: `episode_number`_ | - |
| | _Query: `part_number`_ | - |
| POST | `{{url}}/api/reel/manifest` | **获取播放清单** |
| POST | `{{url}}/api/reel/progress` | **更新播放进度** |

### 基金相关 / 订单

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/fund/order/check` | **判断是否可以参与活动** |
| GET | `{{url}}/api/fund/order/list` | **订单列表** |
| POST | `{{url}}/api/fund/order/create` | **下单并支付** |
| POST | `{{url}}/api/fund/order/evidence` | **提交报销凭证** |

### 悄悄话

| 方法 | 路径 | 名称 / 说明 |
|------|------|-------------|
| POST | `{{url}}/api/whisper/create` | **发送** |
| GET | `{{url}}/api/whisper/sender` | **发出的** |
| GET | `{{url}}/api/whisper/receiver` | **收到的** |
| POST | `{{url}}/api/whisper/reply` | **回复** |
