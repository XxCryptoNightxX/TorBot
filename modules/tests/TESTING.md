# Testing Documentation

We are currently using [`pytest`](https://docs.pytest.org/en/latest/) as our testing framework so if you want to run the test suite. Run `pytest` from the base directory of TorBot or from the `tests` directory. We're using mock objects to simulate HTTP requests and HTML webpages using `mock_requests` and `yattag` which allows us to have much faster tests that don't rely on network connections. In order to create test using these mocks, the general pattern is to create some HTML using [`yattag`](http://www.yattag.org/) and registering the data to a URL using [`requests_mock`](https://requests-mock.readthedocs.io/en/latest/) which will be used to simulate HTTP requests. 


## Offline worker-pool regression checks in this fork

Run `python -m unittest discover -s tests` from the repository root. These focused tests use synthetic callbacks and real bounded threads, without network requests, Tor, or crawling. `multi_thread(..., max_workers=8)` accepts 1–32 workers, drains remaining tasks after callback failures, joins its workers, then raises `WorkerPoolError` with a count and retained failures. Results remain unordered and optional callback arguments retain their legacy tuple form. Callbacks must return and apply their own I/O timeouts; this pool does not cancel an indefinitely blocked callback. The historical full pytest/application/dependency suite is separate and was not run for this queue fix.
