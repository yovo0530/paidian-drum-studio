package com.paidian.drums;

import android.content.ContentValues;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.PluginMethod;
import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;

@CapacitorPlugin(name = "VideoStore")
public class VideoStorePlugin extends Plugin {
    private OutputStream output;
    private Uri uri;
    private File legacyFile;

    @PluginMethod public synchronized void begin(PluginCall call) {
        if (output != null) { call.reject("已有文件正在保存"); return; }
        String filename = call.getString("filename", "拍点.webm").replaceAll("[\\\\/:*?\"<>|]", "_");
        String mime = call.getString("mime", "video/webm");
        try {
            if (Build.VERSION.SDK_INT >= 29) {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.DISPLAY_NAME, filename);
                values.put(MediaStore.MediaColumns.MIME_TYPE, mime);
                values.put(MediaStore.MediaColumns.RELATIVE_PATH, (mime.startsWith("video/") ? Environment.DIRECTORY_MOVIES : Environment.DIRECTORY_DOWNLOADS) + "/拍点");
                values.put(MediaStore.MediaColumns.IS_PENDING, 1);
                uri = getContext().getContentResolver().insert(mime.startsWith("video/") ? MediaStore.Video.Media.EXTERNAL_CONTENT_URI : MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (uri == null) throw new Exception("无法创建视频文件");
                output = getContext().getContentResolver().openOutputStream(uri);
            } else {
                File dir = getContext().getExternalFilesDir(Environment.DIRECTORY_MOVIES);
                if (dir == null) throw new Exception("无法获取存储目录");
                dir.mkdirs();
                legacyFile = new File(dir, filename);
                output = new FileOutputStream(legacyFile);
            }
            if (output == null) throw new Exception("无法写入视频文件");
            call.resolve();
        } catch (Exception e) { abortFile(); call.reject(e.getMessage()); }
    }

    @PluginMethod public synchronized void append(PluginCall call) {
        if (output == null) { call.reject("没有正在保存的文件"); return; }
        try {
            byte[] bytes = Base64.decode(call.getString("data", ""), Base64.DEFAULT);
            output.write(bytes);
            call.resolve();
        } catch (Exception e) { abortFile(); call.reject(e.getMessage()); }
    }

    @PluginMethod public synchronized void finish(PluginCall call) {
        if (output == null) { call.reject("没有正在保存的文件"); return; }
        try {
            output.close();
            output = null;
            if (Build.VERSION.SDK_INT >= 29 && uri != null) {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.IS_PENDING, 0);
                getContext().getContentResolver().update(uri, values, null, null);
            }
            uri = null;
            legacyFile = null;
            call.resolve();
        } catch (Exception e) { abortFile(); call.reject(e.getMessage()); }
    }

    private void abortFile() {
        try { if (output != null) output.close(); } catch (Exception ignored) {}
        output = null;
        if (uri != null) getContext().getContentResolver().delete(uri, null, null);
        if (legacyFile != null) legacyFile.delete();
        uri = null;
        legacyFile = null;
    }
}
