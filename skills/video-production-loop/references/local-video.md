# 离线渲染与音轨替换

## 运行路径

先检查实际输入和工具：Python、ffmpeg、ffprobe；新建复杂动画另查 Node、Remotion、浏览器、字体和网络。复用现有工程，不默认重新安装。纯音轨替换只需 Python + FFmpeg，不启动浏览器、TTS 或 Remotion。

用户明确只保留 BGM 时运行：

```sh
python scripts/mux_bgm.py "silent.mp4" "music.mp3" "revision/final.mp4" --start 0 --gain-db -3 --fade-in 1.2 --fade-out 2.5
```

此脚本替换全部原音轨（不是与原旁白混音），支持可被 FFmpeg 解码且具备有效 duration 的本地文件。输出必须是新 MP4；选段长度不足则拒绝，不能自动循环或用静音填充。保留输入，不重新编码视频包；输出音频 AAC 192k、立体声。检查音轨时长、视频包哈希、完整解码及采样信号；输出记录不是试听证明。长视频的 PCM 检查占用内存，超出预算时需分块独立验证。短视频须按实际时长缩短淡入淡出。音乐听感不合适时调整选段/增益重跑，不改画面。

## 音频素材获取

优先使用用户上传的原始文件，其次使用明确授权且实际可下载的直接链接或服务官方导出。网页链接只代表素材意向；检查下载权限和媒体文件真实性。需要浏览器或解析时，可在确有网络且依赖可安装的环境选用官方 Scrapling Skill（https://scrapling.readthedocs.io/en/latest/ai/agent-skill.html）及其 fetchers，遵守访问限制，不绕过关闭的下载权限；它不是强制依赖。网页正文成功不等于音频获取成功。Flow Music 官方下载说明：https://support.google.com/flow/answer/17084348。仅能读取分享页时保留画面和配乐缺口，要求原文件，不重复无效安装或替换音乐。

## 离线画面备用路径

Remotion 不可用且目标允许时，使用本地绘制的字幕卡、图表或逐帧 PNG 渲染；先确定分辨率、字体、帧数、时序和内容，实际抽帧。可用 Pillow 等已经安装的画面工具，不强制联网安装。FFmpeg 以固定帧率编码已经完成的同尺寸帧序列：

```sh
ffmpeg -framerate 24 -i frames/%06d.png -c:v libx264 -pix_fmt yuv420p -an revision/silent.mp4
```

对于单张字幕卡，可按下例生成片段（秒数与帧率须对应整数帧）：

```sh
ffmpeg -loop 1 -i card.png -t 2 -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,setsar=1" -r 24 -c:v libx264 -pix_fmt yuv420p -an card.mp4
```

各场景按 VideoSpec 整数帧绘制或拼接，同一编码规格才可流复制拼接；不满足时统一重编码。不能将单张静态卡或烟雾测试当成完整动画视频。生成画面后使用 mux_bgm.py 及独立验证工具。复杂动画、新画幅、全片视听需另行验证；不得因工具降级擅自删掉必要效果。

## 独立验收

对照原始需求，使用 ffprobe 与 verify_media.py 检查真实输出；对仅更换 BGM 的结果另比对源视频帧或编码包、记录音乐选段、测量实际电平，试听区间与主体单独标记。输入损坏、音乐过短或静音、输出已存在时不得冒充成功。未听审可以交付技术通过版本，明确未听审。用户素材、绝对路径和成片不提交到通用仓库。
