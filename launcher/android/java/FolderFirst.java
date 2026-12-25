package org.breathoffire3.companion;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import java.io.File;

/**
 * Tells the engine where the player's files are (src/bof3_options.cpp) before it is loaded. .NET loads the engine's library as soon as
 * the game's process starts, long before GameActivity runs, and the game's own settings are read while it loads. Android starts the
 * providers of a process in the order of initOrder, so this one, with the highest number, comes before .NET's.
 */
public final class FolderFirst extends ContentProvider {
    @Override public boolean onCreate() {
        // The same folder as in MainActivity.cs.
        try { android.system.Os.setenv("BOF3_DATA_DIR", new File(getContext().getFilesDir(), "game").getAbsolutePath(), true); }
        catch (android.system.ErrnoException e) { android.util.Log.e("bof3", "The player's folder could not be named", e); }
        return true;
    }
    @Override public Cursor query(Uri u, String[] p, String s, String[] a, String o) { return null; }
    @Override public String getType(Uri u) { return null; }
    @Override public Uri insert(Uri u, ContentValues v) { return null; }
    @Override public int delete(Uri u, String s, String[] a) { return 0; }
    @Override public int update(Uri u, ContentValues v, String s, String[] a) { return 0; }
}
