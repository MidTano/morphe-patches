// SPDX-License-Identifier: GPL-3.0-only
package app.hxreborn.extension.vpnsuper;

import android.app.PendingIntent;
import android.content.Intent;
import android.net.ConnectivityManager;
import android.net.Network;
import android.net.NetworkCapabilities;
import android.net.VpnService;
import android.os.Build;
import android.service.quicksettings.Tile;
import android.service.quicksettings.TileService;
import android.util.Log;

/** System UI tile; delegates VPN commands to the same handler as the home widget. */
public final class VpnQuickTile extends TileService {
    private static final String MAIN = "com.free.vpn.screens.main.MainActivity";

    @Override public void onStartListening() {
        super.onStartListening();
        Tile tile = getQsTile();
        if (tile == null) return;
        tile.setState(isConnected() ? Tile.STATE_ACTIVE : Tile.STATE_INACTIVE);
        tile.updateTile();
    }

    @Override public void onClick() {
        super.onClick();
        if (isLocked()) unlockAndRun(this::toggle);
        else toggle();
    }

    private boolean isConnected() {
        try {
            // Do not treat a tunnel from another VPN app as a connection of VPN Super.
            if (VpnService.prepare(this) != null) return false;
            ConnectivityManager cm = getSystemService(ConnectivityManager.class);
            if (cm == null) return false;
            Network active = cm.getActiveNetwork();
            NetworkCapabilities cap = active == null ? null : cm.getNetworkCapabilities(active);
            return cap != null && cap.hasTransport(NetworkCapabilities.TRANSPORT_VPN);
        } catch (RuntimeException e) {
            Log.w("VpnQuickTile", "VPN state unavailable", e);
            return false;
        }
    }

    @SuppressWarnings("deprecation")
    private void toggle() {
        boolean disconnect = isConnected();
        Intent intent = new Intent().setClassName(this, MAIN)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP)
                .putExtra("vpn_action", disconnect ? "DISCONNECT" : "CONNECT")
                .putExtra("vpn_action_source", "WIDGET");
        if (Build.VERSION.SDK_INT >= 34) {
            PendingIntent pending = PendingIntent.getActivity(this, disconnect ? 2402 : 2401,
                    intent, PendingIntent.FLAG_UPDATE_CURRENT | PendingIntent.FLAG_IMMUTABLE);
            startActivityAndCollapse(pending);
        } else {
            startActivityAndCollapse(intent);
        }
    }
}
