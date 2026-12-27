# 拍点手机版

使用系统浏览器内核实现谱图导入、谱行和小节线校准、四行跟练、节拍器及视频录制。手机端没有自动从录音扒谱功能。

视频按曲长实时录制。Android 的视频保存到“电影/拍点”，实际为 MP4 或 WebM，取决于设备的 MediaRecorder 编码能力。首次导入后请核对每行小节线和连休小节数。当前自动识别适合水平、单列的五线鼓谱。

本目录是 Android 源码。GitHub Actions 构建产物为调试签名 APK，尚需在真实安卓手机上验证导入、跟练、长曲录制和安装权限。

在具备 JDK 21 和 Android SDK 的环境中运行。

```sh
npm ci
npx cap sync android
cd android
./gradlew assembleDebug
```
