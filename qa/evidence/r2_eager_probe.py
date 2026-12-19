import time
from celery import Celery
app = Celery("qa-eager-probe", broker="redis://127.0.0.1:6399/0")
app.conf.update(task_always_eager=True, task_ignore_result=True, broker_connection_retry_on_startup=False)
ran = []
@app.task
def probe(x):
    ran.append(x)
    return x
start=time.time()
probe.delay("ok")
print("eager_ran=", ran, "elapsed=", round(time.time()-start,3))
