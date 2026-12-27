package com.paidian.drums;

import com.getcapacitor.BridgeActivity;
import android.os.Bundle;

public class MainActivity extends BridgeActivity {
    @Override public void onCreate(Bundle savedInstanceState) {
        registerPlugin(VideoStorePlugin.class);
        super.onCreate(savedInstanceState);
    }
}
