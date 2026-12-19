import math
import queue
import threading
import time
import traceback
import logging
import functools
import re

from .misc import format_dict


class Task:
    LOWEST_PRIO = ''
    HIGHEST_PRIO = 'ZZZZZZZ'

    _re_priority = re.compile(r'^[A-Z]{1,6}$')

    class ShouldNotRun(Exception):
        pass

    def __init__(self, *, priority, ttl, _is_special=False):
        """
        @priority: should be a string that matches the following Python regular expression: `[A-Z]{1, 6}`
        @ttl: maximum times to try
        """

        self._priority = priority
        self._ttl = ttl
        self._attempts = 0

        if not _is_special:
            assert Task._re_priority.match(self._priority) is not None

    def __lt__(self, other):
        return self._priority > other._priority

    @property
    def attempts(self):
        return self._attempts

    def should_run(self):
        return self._ttl > 0

    def run(self):
        if not self.should_run():
            raise Task.ShouldNotRun(self)
        else:
            self._ttl -= 1
            self._attempts += 1
            self.go()

    def go():
        pass


class FuncTask(Task):
    def __init__(
        self, *, priority='A', ttl=1, func, kwargs=None, format_kwargs=None, desc=None
    ):
        super().__init__(priority=priority, ttl=ttl)

        self._func = func
        self._kwargs = {} if kwargs is None else kwargs

        self._desc = 'priority=%s, ttl=%s' % (priority, ttl)
        self._desc = '%s. %s' % (self._desc, desc or func.__name__)

        _s = (format_kwargs or format_dict)(kwargs)
        if len(_s) > 0:
            self._desc = '%s: %s' % (self._desc, _s)

    @property
    def kwargs(self):
        return self._kwargs

    def __str__(self):
        return self._desc

    def go(self):
        self._func(**self._kwargs)


class TaskScheduler:
    def __init__(self, *, retry_backoff=1.0, cancel_event=None):
        self._retry_backoff = retry_backoff
        self._cancel_event = cancel_event
        self._init()

    def is_cancelled(self):
        return self._cancel_event is not None and self._cancel_event.is_set()

    def _init(self):
        self._q = queue.PriorityQueue()
        self._threads = []

        self._n_worker = 0
        self._n_worker_lock = threading.Lock()

        self._shutdown_event = threading.Event()
        self._shutdown_task = Task(priority=Task.HIGHEST_PRIO, ttl=1, _is_special=True)

        self._failures = []
        self._failures_lock = threading.Lock()

        self._threading_local = threading.local()
        self._threading_local.task = None

        self._hook_add = None
        self._hook_done = None
        self._hook_retry = None

    def add_task(self, task):
        if self._hook_add:
            self._hook_add()
        self._q.put(task)

    def retry_task(self, task):
        if self._hook_retry:
            self._hook_retry()
        self._q.put(task)

    def wait(self):
        self._q.join()

        with self._failures_lock:
            res, self._failures[:] = self._failures[:], []

        if len(res) > 0:
            logging.error('#Failed: %d' % len(res))
        return res

    def shutdown(self):
        assert len(self._threads) == self._n_worker

        if len(self._threads) == 0:
            return

        for _ in range(len(self._threads)):
            self.add_task(self._shutdown_task)

        self._shutdown_event.wait()

        for _ in self._threads:
            _.join()

        self._init()

    def _onshutdown(self):
        with self._n_worker_lock:
            self._n_worker -= 1

            if self._n_worker == 0:
                self._shutdown_event.set()

    def start(
        self,
        *,
        n_worker=3,
        WorkerFactory=threading.Thread,
        hook_add=None,
        hook_done=None,
        hook_retry=None,
    ):
        assert n_worker > 0
        self._n_worker = n_worker
        n = math.floor(math.log10(n_worker)) + 1
        for i in range(1, n_worker + 1):
            t = WorkerFactory(
                target=self._func_work, daemon=True, name='%%0%dd' % n % i
            )
            t.start()
            self._threads.append(t)

        self._hook_add = hook_add
        self._hook_done = hook_done
        self._hook_retry = hook_retry

    def register_task(self, func=None, *, FuncTaskFactory=FuncTask, **_kwargs):
        if func is None:
            return functools.partial(
                self.register_task, FuncTaskFactory=FuncTaskFactory, **_kwargs
            )

        @functools.wraps(func)
        def _func(**kwargs):
            self.add_task(FuncTaskFactory(func=func, kwargs=kwargs, **_kwargs))

        return _func

    def _add_failure(self, _failure):
        with self._failures_lock:
            self._failures.append(_failure)

    def _func_work(self):
        logging.debug('started')

        while True:
            task = self._q.get()
            self._threading_local.task = task

            if task is self._shutdown_task:
                self._onshutdown()
                logging.debug('shutdowned')
                break

            if self.is_cancelled():
                logging.info('[Cancelled] %s' % task)
                self._q.task_done()
                continue

            try:
                logging.info('[.....] %s' % task)
                task.run()
                if self._hook_done:
                    self._hook_done()
            except Exception:
                tb_msg = traceback.format_exc()
                if self.is_cancelled():
                    logging.info('[Cancelled] %s' % task)
                elif task.should_run():
                    delay = self._retry_backoff * (2 ** (task.attempts - 1))
                    if delay > 0:
                        if self._cancel_event is not None:
                            self._cancel_event.wait(delay)
                        else:
                            time.sleep(delay)
                    self.retry_task(task)
                    logging.warning(
                        '[Retry later, attempt %d] %s\n%s'
                        % (task.attempts + 1, task, tb_msg)
                    )
                else:
                    self._add_failure((task, tb_msg))
                    logging.error('[Failed] %s\n%s' % (task, tb_msg))
            else:
                logging.info('[Done.] %s' % task)

            self._q.task_done()

    def current_task(self):
        return self._threading_local.task

    @property
    def d(self):
        try:
            self._threading_local.d
        except AttributeError:
            self._threading_local.d = {}

        return self._threading_local.d

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        self.shutdown()
