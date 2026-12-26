"""Evidence recipe: the agent connection. The camera window with an agent connected, at rest, on hover,
with camera pictures, and without a picture; the Agent page of the settings, off and on. The app
before it has no agent, so its stills show the same windows without a sign, and the Alerts page in
the place of the Agent page. evidence.py runs it."""
from stage import bambu_cam, end, grab, live, point, refresh, start

app = start()
w = app.widget
AGENT = hasattr(bambu_cam, "AgentPane")


def agents(n, pictures=False):
    if AGENT:
        app.agent_on = app.agent_pictures = False
        if n:
            app.agent_on, app.agent_pictures = True, pictures
        app.on_agent_sessions(n)


def still(name, pointed=False):
    point(w, pointed)
    grab(name, w.geometry())


live(app)
agents(1)
still("1-agent-at-rest")
still("2-agent-on-hover", True)
agents(1, pictures=True)
still("3-agent-with-pictures")
agents(2, pictures=True)
w.image = None  # the camera did not send a picture yet
w._rebuild()
refresh(w)
still("4-agent-without-picture")
live(app)

agents(0)
app.open_settings("agent" if AGENT else "alerts")
grab("5-agent-page-off", w.geometry())
if AGENT:
    app.set_agent(True)
    app.on_agent_sessions(1)
    app.set_agent_pictures(True)
    w.page.refresh()
grab("6-agent-page-on", w.geometry())
app.close_settings()
end()
