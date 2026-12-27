"""Evidence recipe: the settings, the setup of the print watcher and the update. In the old app they
are a menu and separate windows. evidence.py runs it."""
from stage import OLD, TMP, bambu_cam, end, grab, live, old_menu, show_menu, show_window, start

app = start()
w = app.widget
live(app)
release = bambu_cam.Release("1.12.0", bambu_cam.RELEASES_PAGE, "", "")
bambu_cam.detector_downloads = lambda: (bambu_cam.OBICO.model, *bambu_cam.RUNTIMES["linux", "x86_64", (3, 12)])
own = {**bambu_cam.load_watcher(), "source": "own", "address": "https://models.example.com", "model": "qwen3.5:4b"}


if OLD:
    show_menu("1-window", old_menu(app), "Size")
    show_menu("2-timelapse", old_menu(app), "Timelapse", "Steady bed")
    show_menu("3-alerts", old_menu(app))
    show_window("5-watcher-detector", bambu_cam.WatcherDialog(bambu_cam.load_watcher()))
    show_window("6-watcher-own-model", bambu_cam.WatcherDialog(own))
    loading = bambu_cam.WatcherDialog(bambu_cam.load_watcher())
    loading.set_busy("Downloading… 40%")
    show_window("13-watcher-download", loading)
    app.updates.checked(release)
    app.installs, names = True, iter(("8-update", "9-update-during-a-print"))
    bambu_cam.QMessageBox.exec = lambda box: show_window(next(names), box) or 0
    app.update_from_message()
    app.print_state = "RUNNING"
    app.update_clicked()
    app.installs = False
    app.update_clicked()
    show_window("10-update-linux", app.apt_window)
    end()


def still(name, page, view=""):
    app.open_settings(page, view)
    grab(name, w.geometry())
    return w.page.pane


still("1-window", "window")
app.set_timelapse("same")
still("2-timelapse", "timelapse")
still("3-alerts", "alerts")
still("4-bambu-cam", "program")
still("5-watcher-detector", "alerts", "watcher")
app.watcher = own
app.widget.page.leave()
pane = still("6-watcher-own-model", "alerts", "watcher")


class Asked:
    """A test of the model that is over: its server is on the internet, and nobody allowed it yet."""
    def wait(self):
        pass


pane.worker = Asked()
pane.on_tested(bambu_cam.Unconfirmed("models.example.com"))
grab("7-watcher-consent", w.geometry())
app.close_settings()
app.watcher = bambu_cam.load_watcher()
pane = still("13-watcher-download", "alerts", "watcher")
pane.worker = Asked()  # it stands for the download too
pane.sync()
pane.on_progress(40)
grab("13-watcher-download", w.geometry())
pane.worker = None
app.close_settings()
app.updates.checked(release)
app.installs = True
still("8-update", "program", "update")
app.print_state = "RUNNING"
app.refresh()
grab("9-update-during-a-print", w.geometry())
app.installs = False
app.refresh()
grab("10-update-linux", w.geometry())
app.installs, app.print_state, app.updates.failed = True, None, True
app.refresh()
grab("11-update-failed", w.geometry())
app.close_settings()
app.watch.failure, w.link = "spaghetti", "lost"
w.stream = w.stream or bambu_cam.Stream(w.cfg)
still("12-needs-you", "window")
app.close_settings()
app.watch.failure, w.link = None, "live"
if hasattr(bambu_cam, "NIGHTLY_ADD"):  # Updates: Stable / Nightly; the old app has no such states
    bambu_cam.NIGHTLY_SOURCE = TMP / "bambu-cam-nightly.list"
    u, version = app.updates, app.updates.version
    u.release, u.state, u.failed, app.checked = None, "none", False, ""
    app.installs = True
    app.set_channel("nightly")
    still("14-updates-nightly", "program")
    app.set_channel("stable")
    u.version = f"{version}+nightly.20261228"
    app.refresh()
    grab("15-updates-keep-nightly", w.geometry())
    u.version, app.installs = version, False
    app.set_channel("nightly")
    app.refresh()
    grab("16-updates-linux-add", w.geometry())
    bambu_cam.NIGHTLY_SOURCE.write_text("deb …\n")
    app.set_channel("stable")
    grab("17-updates-linux-remove", w.geometry())
end()
