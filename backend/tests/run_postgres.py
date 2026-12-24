"""Run the suite against a disposable loopback PostgreSQL cluster in a temporary directory."""
import os
from pathlib import Path
import secrets
import socket
import subprocess
import sys
import tempfile
from urllib.parse import quote


def main():
    bindir = Path(os.environ["PG_BINDIR"])
    with tempfile.TemporaryDirectory(prefix="salesgenie-pg-") as folder:
        root=Path(folder)
        password=secrets.token_urlsafe(30)
        pwfile=root/"init-password"
        pwfile.write_text(password)
        data=str(root/"data")
        with socket.socket() as sock:
            sock.bind(("127.0.0.1",0))
            port=sock.getsockname()[1]
        flags={"creationflags":getattr(subprocess,"CREATE_NO_WINDOW",0)}
        subprocess.run([str(bindir/"initdb"),"-D",data,"-U","test_owner","--auth=scram-sha-256",
                        "--encoding=UTF8","--locale=C","--pwfile",str(pwfile)],check=True,**flags)
        pwfile.unlink()
        ctl=str(bindir/"pg_ctl")
        subprocess.run([ctl,"-D",data,"-l",str(root/"server.log"),"-o",f"-p {port} -h 127.0.0.1","-w","start"],check=True,**flags)
        try:
            url=f"postgresql+psycopg2://test_owner:{quote(password)}@127.0.0.1:{port}/postgres"
            env=dict(os.environ,SALESGENIE_TEST_DATABASE_URL=url,DATABASE_URL=url)
            subprocess.run([sys.executable,"-m","pytest","-q","backend/tests","--disable-warnings","--tb=short"],env=env,check=True)
        finally:
            subprocess.run([ctl,"-D",data,"-m","fast","-w","stop"],check=True,**flags)


if __name__=="__main__":
    main()
