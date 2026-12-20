import subprocess
import platform
import os
import sys
import shutil
import glob
import tempfile

from dl_coursera import app_name, app_version


def _generate_self_signed_pfx(path, password):
    import datetime

    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import rsa
    from cryptography.hazmat.primitives.serialization import pkcs12
    from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, 'dl_coursera')])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (
        x509.CertificateBuilder()
        .subject_name(name)
        .issuer_name(name)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - datetime.timedelta(minutes=5))
        .not_valid_after(now + datetime.timedelta(days=365))
        .add_extension(
            x509.KeyUsage(
                digital_signature=True,
                content_commitment=False,
                key_encipherment=False,
                data_encipherment=False,
                key_agreement=False,
                key_cert_sign=False,
                crl_sign=False,
                encipher_only=False,
                decipher_only=False,
            ),
            critical=True,
        )
        .add_extension(
            x509.ExtendedKeyUsage([ExtendedKeyUsageOID.CODE_SIGNING]),
            critical=False,
        )
        .sign(key, hashes.SHA256())
    )

    pfx = pkcs12.serialize_key_and_certificates(
        name=b'dl_coursera',
        key=key,
        cert=cert,
        cas=None,
        encryption_algorithm=serialization.BestAvailableEncryption(
            password.encode('utf-8')
        ),
    )
    with open(path, 'wb') as ofs:
        ofs.write(pfx)


def _find_signtool():
    signtool = shutil.which('signtool')
    if signtool:
        return signtool

    candidates = glob.glob(
        r'C:\Program Files (x86)\Windows Kits\10\bin\10.0.*\x64\signtool.exe'
    )
    if not candidates:
        raise FileNotFoundError('signtool.exe not found')
    return sorted(candidates)[-1]


def _sign_windows_executable(exe):
    password = 'changeit'
    pfx_fd, pfx_path = tempfile.mkstemp(suffix='.pfx')
    os.close(pfx_fd)

    try:
        _generate_self_signed_pfx(pfx_path, password)
        subprocess.run(
            [
                _find_signtool(),
                'sign',
                '/fd',
                'SHA256',
                '/f',
                pfx_path,
                '/p',
                password,
                '/tr',
                'http://timestamp.digicert.com',
                '/td',
                'SHA256',
                exe,
            ],
            check=True,
        )
    finally:
        os.unlink(pfx_path)


def _build_nuitka(script, exe, outdir, extra_args=()):
    env = dict(os.environ)
    env['PYTHONPATH'] = os.getcwd()
    cmd = [
        sys.executable,
        '-m',
        'nuitka',
        '--follow-imports',
        '--standalone',
        '--onefile',
        '--assume-yes-for-downloads',
        '--include-module=lxml.etree',
        '--include-package-data=dl_coursera.resource',
        '--include-package-data=textual',
        '--output-dir=tmp/nuitka/' + outdir,
        '--output-filename=' + exe,
        *extra_args,
        script,
    ]
    subprocess.run(cmd, check=True, env=env)


def _smoke_gui(exe_path):
    import queue
    import threading
    import time
    import urllib.request

    proc = subprocess.Popen(
        [exe_path, '--no-browser', '--port', '0'],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    lines = queue.Queue()

    def _reader():
        for line in proc.stdout:
            lines.put(line)

    threading.Thread(target=_reader, daemon=True).start()

    url = None
    deadline = time.time() + 30
    while time.time() < deadline:
        try:
            line = lines.get(timeout=0.2)
        except queue.Empty:
            if proc.poll() is not None:
                break
            continue
        if 'running at ' in line:
            url = line.split('running at ', 1)[1].strip()
            break

    try:
        if not url:
            raise RuntimeError('GUI server did not report a URL')
        with urllib.request.urlopen(url, timeout=10) as resp:
            body = resp.read()
            if resp.status != 200 or b'api-token' not in body:
                raise RuntimeError('GUI server did not serve the UI')
    finally:
        if platform.system() == 'Windows':
            subprocess.run(
                ['taskkill', '/F', '/T', '/PID', str(proc.pid)],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        else:
            proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
        if proc.stdout is not None:
            proc.stdout.close()


def main():
    outdir = f'{app_name}-{app_version}-nuitka-{platform.system()}-{platform.machine()}'
    ext = '.exe' if platform.system() == 'Windows' else ''
    cli_exe = app_name + ext
    gui_exe = 'dl_coursera_gui' + ext

    os.makedirs(os.path.join('tmp', 'nuitka'), exist_ok=True)
    _build_nuitka('dl_coursera_run.py', cli_exe, outdir)
    gui_extra = (
        ['--windows-console-mode=disable'] if platform.system() == 'Windows' else []
    )
    _build_nuitka('dl_coursera_gui.py', gui_exe, outdir, gui_extra)

    os.chdir(os.path.join('tmp', 'nuitka'))

    subprocess.run([os.path.join(outdir, cli_exe), '--version'], check=True)
    subprocess.run([os.path.join(outdir, cli_exe), '--help'], check=True)
    subprocess.run([os.path.join(outdir, gui_exe), '--version'], check=True)
    _smoke_gui(os.path.join(outdir, gui_exe))

    for script_name in ('dl_coursera_run', 'dl_coursera_gui'):
        for suffix in ('.build', '.dist', '.onefile-build'):
            shutil.rmtree(
                os.path.join(outdir, script_name + suffix),
                ignore_errors=True,
            )
    if platform.system() == 'Windows':
        _sign_windows_executable(os.path.join(outdir, cli_exe))
        _sign_windows_executable(os.path.join(outdir, gui_exe))
    shutil.make_archive(
        base_name=outdir, format="zip", root_dir=outdir, base_dir='.', verbose=True
    )


if __name__ == '__main__':
    main()
