"""Run strict PDF inspection in a disposable, resource-limited interpreter."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading

MEMORY_BYTES = 128 * 1024 * 1024
TIMEOUT_SECONDS = 5
_slot = threading.BoundedSemaphore(1)
_worker = Path(__file__).resolve()

# The worker communicates only a fixed exit status. Parser output is discarded.
INVALID, ENCRYPTED, PAGE_COUNT, RESOURCE_LIMIT = range(10, 14)
_errors = {
    INVALID: 'The PDF could not be read. Choose a valid, unencrypted PDF.',
    ENCRYPTED: 'Password-protected PDFs are not supported.',
    PAGE_COUNT: 'Use a PDF containing 1 to 50 pages.',
    RESOURCE_LIMIT: 'The PDF exceeds the validation resource limit.',
}


class PdfValidationUnavailable(RuntimeError):
    pass


def validate_pdf(content):
    if not _slot.acquire(blocking=False):
        raise PdfValidationUnavailable('PDF validation is busy. Please retry.')
    try:
        executable = sys.executable
        environment = {}
        if os.name == 'nt':
            # Start the real interpreter so a timeout kills the parser itself,
            # while retaining the virtual environment selected by its launcher.
            executable = sys._base_executable
            environment = {'SystemRoot': os.environ['SystemRoot'], '__PYVENV_LAUNCHER__': sys.executable}
        # A file keeps input writes outside the child timeout (no blocking pipe).
        with tempfile.TemporaryFile() as document:
            document.write(content)
            document.seek(0)
            result = subprocess.run(
                [executable, '-I', '-B', str(_worker)], stdin=document,
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=environment,
                timeout=TIMEOUT_SECONDS, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0),
            )
        if result.returncode in _errors:
            raise ValueError(_errors[result.returncode])
        if result.returncode != 0:
            raise PdfValidationUnavailable('PDF validation is unavailable. Please retry.')
    except subprocess.TimeoutExpired:
        raise ValueError(_errors[RESOURCE_LIMIT]) from None
    except OSError as error:
        raise PdfValidationUnavailable('PDF validation is unavailable. Please retry.') from error
    finally:
        _slot.release()


def _limit_memory():
    if os.name != 'nt':
        import resource
        _, hard = resource.getrlimit(resource.RLIMIT_AS)
        limit = MEMORY_BYTES if hard == resource.RLIM_INFINITY else min(MEMORY_BYTES, hard)
        resource.setrlimit(resource.RLIMIT_AS, (limit, limit))
        return

    import ctypes as ct
    from ctypes import wintypes as wt

    class BasicLimits(ct.Structure):
        _fields_ = [('process_time', ct.c_int64), ('job_time', ct.c_int64), ('flags', wt.DWORD),
                    ('min_working_set', ct.c_size_t), ('max_working_set', ct.c_size_t),
                    ('active_processes', wt.DWORD), ('affinity', ct.c_size_t),
                    ('priority', wt.DWORD), ('scheduling', wt.DWORD)]

    class ExtendedLimits(ct.Structure):
        _fields_ = [('basic', BasicLimits), ('io_counters', ct.c_uint64 * 6),
                    ('process_memory', ct.c_size_t), ('job_memory', ct.c_size_t),
                    ('peak_process_memory', ct.c_size_t), ('peak_job_memory', ct.c_size_t)]

    kernel = ct.WinDLL('kernel32', use_last_error=True)
    kernel.CreateJobObjectW.argtypes = [ct.c_void_p, wt.LPCWSTR]
    kernel.CreateJobObjectW.restype = wt.HANDLE
    kernel.SetInformationJobObject.argtypes = [wt.HANDLE, ct.c_int, ct.c_void_p, wt.DWORD]
    kernel.AssignProcessToJobObject.argtypes = [wt.HANDLE, wt.HANDLE]
    kernel.GetCurrentProcess.restype = wt.HANDLE
    limits = ExtendedLimits()
    limits.basic.flags = 0x100  # JOB_OBJECT_LIMIT_PROCESS_MEMORY
    limits.process_memory = MEMORY_BYTES
    job = kernel.CreateJobObjectW(None, None)
    # Keep the job handle for the entire lifetime of this one-shot process.
    if not job or not kernel.SetInformationJobObject(job, 9, ct.byref(limits), ct.sizeof(limits)):
        raise ct.WinError(ct.get_last_error())
    if not kernel.AssignProcessToJobObject(job, kernel.GetCurrentProcess()):
        raise ct.WinError(ct.get_last_error())


def _inspect():
    _limit_memory()
    from io import BytesIO
    from pypdf import PdfReader

    try:
        reader = PdfReader(BytesIO(sys.stdin.buffer.read()), strict=True)
        if reader.is_encrypted:
            return ENCRYPTED
        if not 1 <= len(reader.pages) <= 50:
            return PAGE_COUNT
    except MemoryError:
        return RESOURCE_LIMIT
    except Exception:
        return INVALID
    return 0


if __name__ == '__main__':
    sys.exit(_inspect())
