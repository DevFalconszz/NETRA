package dev.netra.mobile

import android.app.Activity
import android.app.PendingIntent
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.content.pm.PackageInstaller
import android.net.Uri
import android.os.Build
import android.provider.Settings
import java.io.File

/**
 * Instalação do APK já baixado e conferido, pelo instalador do próprio Android: o sistema SEMPRE pede a confirmação do
 * usuário e só aceita um APK assinado com a mesma chave do aplicativo instalado. Não pôde ser validado em aparelho.
 */
object UpdateInstaller {
    const val ACTION = "dev.netra.mobile.UPDATE_STATUS"

    fun canInstall(context: Context): Boolean = context.packageManager.canRequestPackageInstalls()

    fun permissionIntent(context: Context): Intent =
        Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES, Uri.parse("package:${context.packageName}"))

    fun message(status: Int, fallback: String?): String = when (status) {
        PackageInstaller.STATUS_SUCCESS -> "Atualização instalada."
        PackageInstaller.STATUS_FAILURE_INCOMPATIBLE ->
            "O APK novo foi assinado com outra chave. Desinstale o NETRA e instale de novo (isso apaga os dados locais do app)."
        PackageInstaller.STATUS_FAILURE_STORAGE -> "Sem espaço no aparelho para instalar."
        PackageInstaller.STATUS_FAILURE_BLOCKED -> "O aparelho bloqueou a instalação."
        PackageInstaller.STATUS_FAILURE_ABORTED -> "Instalação cancelada."
        else -> "Não foi possível instalar (${fallback ?: "erro $status"})."
    }

    /** Registra o receptor do resultado; devolva-o a [unregister] ao sair da tela. */
    fun register(activity: Activity, onResult: (String) -> Unit): BroadcastReceiver {
        val receiver = object : BroadcastReceiver() {
            override fun onReceive(context: Context, intent: Intent) {
                val status = intent.getIntExtra(PackageInstaller.EXTRA_STATUS, PackageInstaller.STATUS_FAILURE)
                if (status == PackageInstaller.STATUS_PENDING_USER_ACTION) {
                    val confirm = if (Build.VERSION.SDK_INT >= 33) intent.getParcelableExtra(Intent.EXTRA_INTENT, Intent::class.java)
                    else @Suppress("DEPRECATION") intent.getParcelableExtra(Intent.EXTRA_INTENT)
                    if (confirm != null) activity.startActivity(confirm)
                } else {
                    onResult(message(status, intent.getStringExtra(PackageInstaller.EXTRA_STATUS_MESSAGE)))
                }
            }
        }
        val filter = IntentFilter(ACTION)
        if (Build.VERSION.SDK_INT >= 33) activity.registerReceiver(receiver, filter, Context.RECEIVER_NOT_EXPORTED)
        else activity.registerReceiver(receiver, filter)
        return receiver
    }

    fun unregister(activity: Activity, receiver: BroadcastReceiver?) {
        receiver?.let { runCatching { activity.unregisterReceiver(it) } }
    }

    fun install(context: Context, apk: File) {
        val installer = context.packageManager.packageInstaller
        val params = PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL).apply { setAppPackageName(context.packageName) }
        val id = installer.createSession(params)
        installer.openSession(id).use { session ->
            apk.inputStream().use { input -> session.openWrite("netra-update.apk", 0, apk.length()).use { output -> input.copyTo(output); session.fsync(output) } }
            val flags = PendingIntent.FLAG_UPDATE_CURRENT or (if (Build.VERSION.SDK_INT >= 31) PendingIntent.FLAG_MUTABLE else 0)
            val callback = PendingIntent.getBroadcast(context, id, Intent(ACTION).setPackage(context.packageName), flags)
            session.commit(callback.intentSender)
        }
    }
}
