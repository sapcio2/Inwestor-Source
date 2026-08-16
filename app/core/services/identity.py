from __future__ import annotations

import sqlite3
from dataclasses import dataclass, asdict
from datetime import datetime, timedelta, timezone
from enum import StrEnum
import hashlib, hmac, secrets, sqlite3
from typing import Any

class UserRole(StrEnum):
    ADMIN="ADMIN"; USER="USER"; READONLY="READONLY"

class IdentityError(ValueError): pass
class UserNotFoundError(IdentityError): pass
class UserConflictError(IdentityError): pass
class InvalidCredentialsError(IdentityError): pass
class PasswordPolicyError(IdentityError): pass
class SessionNotFoundError(IdentityError): pass

@dataclass(frozen=True, slots=True)
class UserIdentity:
    id:int; username:str; display_name:str; role:str; enabled:bool
    must_change_password:bool; created_at:str; updated_at:str; last_login_at:str
    def to_dict(self)->dict[str,Any]: return asdict(self)

@dataclass(frozen=True, slots=True)
class SessionIdentity:
    id:int; user_id:int; created_at:str; expires_at:str; last_seen_at:str
    revoked_at:str; client_name:str; remote_address:str; user_agent:str
    @property
    def revoked(self)->bool: return bool(self.revoked_at)
    def to_dict(self)->dict[str,Any]:
        data=asdict(self); data["revoked"]=self.revoked; return data

@dataclass(frozen=True, slots=True)
class CreatedSession:
    token:str; session:SessionIdentity; user:UserIdentity

class PasswordHasher:
    ALGORITHM="scrypt"; N=2**14; R=8; P=1; DKLEN=32; SALT_BYTES=16
    @classmethod
    def validate_password(cls,password:str)->None:
        value=str(password)
        if len(value)<12: raise PasswordPolicyError("Hasło musi mieć co najmniej 12 znaków.")
        if len(value)>256: raise PasswordPolicyError("Hasło jest zbyt długie.")
        if not any(c.islower() for c in value): raise PasswordPolicyError("Hasło musi zawierać małą literę.")
        if not any(c.isupper() for c in value): raise PasswordPolicyError("Hasło musi zawierać wielką literę.")
        if not any(c.isdigit() for c in value): raise PasswordPolicyError("Hasło musi zawierać cyfrę.")
        if value.strip()!=value: raise PasswordPolicyError("Hasło nie może zaczynać się ani kończyć spacją.")
    @classmethod
    def hash_password(cls,password:str)->str:
        cls.validate_password(password); salt=secrets.token_bytes(cls.SALT_BYTES)
        digest=hashlib.scrypt(password.encode(),salt=salt,n=cls.N,r=cls.R,p=cls.P,dklen=cls.DKLEN)
        return "$".join((cls.ALGORITHM,str(cls.N),str(cls.R),str(cls.P),salt.hex(),digest.hex()))
    @classmethod
    def verify_password(cls,password:str,encoded:str)->bool:
        try:
            alg,n,r,p,salt_hex,digest_hex=str(encoded).split("$",5)
            if alg!=cls.ALGORITHM: return False
            expected=bytes.fromhex(digest_hex)
            actual=hashlib.scrypt(str(password).encode(),salt=bytes.fromhex(salt_hex),n=int(n),r=int(r),p=int(p),dklen=len(expected))
        except (TypeError,ValueError): return False
        return hmac.compare_digest(actual,expected)

class IdentityService:
    TOKEN_BYTES=32; DEFAULT_HOURS=12; MAX_HOURS=720
    def __init__(self,connection:sqlite3.Connection): self.connection=connection
    @staticmethod
    def _now()->str: return datetime.now(timezone.utc).isoformat(timespec="seconds")
    @staticmethod
    def _token_hash(token:str)->str:
        value=str(token).strip()
        if not value: raise InvalidCredentialsError("Token sesji jest pusty.")
        return hashlib.sha256(value.encode()).hexdigest()
    @staticmethod
    def _username(value:str)->str:
        value=str(value).strip().lower()
        if not 3<=len(value)<=64: raise IdentityError("Nazwa użytkownika musi mieć 3–64 znaki.")
        allowed=set("abcdefghijklmnopqrstuvwxyz0123456789._-")
        if any(c not in allowed for c in value): raise IdentityError("Nieprawidłowa nazwa użytkownika.")
        return value
    @staticmethod
    def _role(value:str)->str:
        try: return UserRole(str(value).strip().upper()).value
        except ValueError as exc: raise IdentityError(f"Nieobsługiwana rola: {value}.") from exc
    def create_user(self,*,username:str,password:str,display_name:str="",role:str=UserRole.USER,enabled:bool=True,must_change_password:bool=True)->UserIdentity:
        username=self._username(username); role=self._role(role); now=self._now()
        try:
            cur=self.connection.execute("""INSERT INTO auth_users(username,display_name,password_hash,role,enabled,must_change_password,created_at,updated_at,last_login_at)
            VALUES(?,?,?,?,?,?,?,?, '')""",(username,str(display_name).strip() or username,PasswordHasher.hash_password(password),role,int(enabled),int(must_change_password),now,now))
            self.connection.commit()
        except sqlite3.IntegrityError as exc:
            self.connection.rollback(); raise UserConflictError(f"Użytkownik {username} już istnieje.") from exc
        return self.get_user(cur.lastrowid)
    def get_user(self,user_id:int)->UserIdentity:
        row=self.connection.execute("SELECT id,username,display_name,role,enabled,must_change_password,created_at,updated_at,last_login_at FROM auth_users WHERE id=?",(int(user_id),)).fetchone()
        if row is None: raise UserNotFoundError(f"Nie znaleziono użytkownika {user_id}.")
        return self._user(row)
    def list_users(self) -> list[UserIdentity]:
        rows = self.connection.execute(
            "SELECT id,username,display_name,role,enabled,must_change_password,created_at,updated_at,last_login_at "
            "FROM auth_users ORDER BY username"
        ).fetchall()
        return [self._user(row) for row in rows]

    def update_user(self, user_id: int, *, display_name: str | None = None,
                    role: str | None = None,
                    must_change_password: bool | None = None) -> UserIdentity:
        current = self.get_user(user_id)
        updates: list[str] = []
        values: list[Any] = []
        if display_name is not None:
            name = str(display_name).strip()
            if not name or len(name) > 120:
                raise IdentityError("Nieprawidłowa nazwa wyświetlana.")
            updates.append("display_name = ?"); values.append(name)
        if role is not None:
            normalized = self._role(role)
            if (current.role == UserRole.ADMIN.value and current.enabled
                    and normalized != UserRole.ADMIN.value
                    and self._enabled_admin_count() <= 1):
                raise IdentityError("Nie można zdegradować ostatniego aktywnego administratora.")
            updates.append("role = ?"); values.append(normalized)
        if must_change_password is not None:
            updates.append("must_change_password = ?"); values.append(int(bool(must_change_password)))
        if not updates:
            raise IdentityError("Nie przekazano żadnych zmian.")
        updates.append("updated_at = ?"); values.append(self._now()); values.append(int(user_id))
        self.connection.execute(
            f"UPDATE auth_users SET {', '.join(updates)} WHERE id = ?",
            tuple(values),
        )
        self.connection.commit()
        return self.get_user(user_id)

    def change_own_password(self, user_id: int, *, current_password: str,
                            new_password: str) -> UserIdentity:
        row = self.connection.execute(
            "SELECT password_hash FROM auth_users WHERE id = ?", (int(user_id),)
        ).fetchone()
        if row is None:
            raise UserNotFoundError(f"Nie znaleziono użytkownika {user_id}.")
        if not PasswordHasher.verify_password(current_password, row["password_hash"]):
            raise InvalidCredentialsError("Obecne hasło jest nieprawidłowe.")
        return self.change_password(user_id, new_password=new_password, must_change_password=False)

    def reset_password(self, user_id: int, *, new_password: str) -> UserIdentity:
        return self.change_password(user_id, new_password=new_password, must_change_password=True)

    def _enabled_admin_count(self) -> int:
        row = self.connection.execute(
            "SELECT COUNT(*) FROM auth_users WHERE role='ADMIN' AND enabled=1"
        ).fetchone()
        return int(row[0])

    def authenticate(self,*,username:str,password:str)->UserIdentity:
        username=self._username(username)
        row=self.connection.execute("SELECT * FROM auth_users WHERE username=?",(username,)).fetchone()
        if row is None:
            hashlib.scrypt(str(password).encode(),salt=b"\0"*16,n=PasswordHasher.N,r=PasswordHasher.R,p=PasswordHasher.P,dklen=32)
            raise InvalidCredentialsError("Nieprawidłowa nazwa użytkownika lub hasło.")
        if not row["enabled"] or not PasswordHasher.verify_password(password,row["password_hash"]):
            raise InvalidCredentialsError("Nieprawidłowa nazwa użytkownika lub hasło.")
        now=self._now(); self.connection.execute("UPDATE auth_users SET last_login_at=?,updated_at=? WHERE id=?",(now,now,row["id"])); self.connection.commit()
        return self.get_user(row["id"])
    def change_password(self,user_id:int,*,new_password:str,must_change_password:bool=False)->UserIdentity:
        self.get_user(user_id); now=self._now()
        self.connection.execute("UPDATE auth_users SET password_hash=?,must_change_password=?,updated_at=? WHERE id=?",(PasswordHasher.hash_password(new_password),int(must_change_password),now,user_id))
        self.connection.execute("UPDATE auth_sessions SET revoked_at=? WHERE user_id=? AND revoked_at=''",(now,user_id)); self.connection.commit()
        return self.get_user(user_id)
    def set_enabled(self, user_id: int, enabled: bool) -> UserIdentity:
        current = self.get_user(user_id)
        if (not enabled and current.enabled and current.role == UserRole.ADMIN.value
                and self._enabled_admin_count() <= 1):
            raise IdentityError("Nie można wyłączyć ostatniego aktywnego administratora.")
        now = self._now()
        self.connection.execute(
            "UPDATE auth_users SET enabled=?,updated_at=? WHERE id=?",
            (int(bool(enabled)), now, int(user_id)),
        )
        if not enabled:
            self.connection.execute(
                "UPDATE auth_sessions SET revoked_at=? WHERE user_id=? AND revoked_at=''",
                (now, int(user_id)),
            )
        self.connection.commit()
        return self.get_user(user_id)
    def delete_user(self, user_id: int) -> UserIdentity:
        current = self.get_user(user_id)
        if (
            current.role == UserRole.ADMIN.value
            and current.enabled
            and self._enabled_admin_count() <= 1
        ):
            raise IdentityError(
                "Nie można usunąć ostatniego aktywnego administratora."
            )

        def table_exists(name: str) -> bool:
            return self.connection.execute(
                "SELECT 1 FROM sqlite_master "
                "WHERE type='table' AND name=? LIMIT 1",
                (name,),
            ).fetchone() is not None

        ownership_tables = (
            ("trade_owners", "trade_id", "trades"),
            ("cash_operation_owners", "cash_operation_id", "cash_operations"),
            ("pending_order_owners", "pending_order_id", "pending_orders"),
            ("import_owners", "import_id", "imports"),
            ("alert_owners", "alert_id", "alerts"),
            ("calendar_event_owners", "calendar_event_id", "calendar_events"),
            ("purchase_plan_owners", "purchase_plan_id", "purchase_plans"),
            ("generated_report_owners", "generated_report_id", "generated_reports"),
            ("portfolio_simulation_owners", "portfolio_simulation_id", "portfolio_simulations"),
            ("decision_analysis_owners", "decision_analysis_id", "decision_analyses"),
            ("analytics_snapshot_owners", "analytics_snapshot_id", "analytics_snapshots"),
            ("scanner_run_owners", "scanner_run_id", "scanner_runs"),
            ("decision_snapshot_history_owners", "snapshot_id", "decision_snapshot_history"),
            ("decision_recheck_history_owners", "recheck_id", "decision_recheck_history"),
        )

        try:
            for owner_table, owner_column, parent_table in ownership_tables:
                if not table_exists(owner_table):
                    continue
                owned = self.connection.execute(
                    f"SELECT {owner_column} FROM {owner_table} WHERE user_id=?",
                    (int(user_id),),
                ).fetchall()
                self.connection.execute(
                    f"DELETE FROM {owner_table} WHERE user_id=?",
                    (int(user_id),),
                )
                if not table_exists(parent_table):
                    continue
                for row in owned:
                    parent_id = int(row[0])
                    still_owned = self.connection.execute(
                        f"SELECT 1 FROM {owner_table} "
                        f"WHERE {owner_column}=? LIMIT 1",
                        (parent_id,),
                    ).fetchone()
                    if still_owned is None:
                        self.connection.execute(
                            f"DELETE FROM {parent_table} WHERE id=?",
                            (parent_id,),
                        )

            tables = self.connection.execute(
                "SELECT name FROM sqlite_master WHERE type='table'"
            ).fetchall()
            for table_row in tables:
                table = str(table_row[0])
                if table == "auth_users":
                    continue
                quoted = '"' + table.replace('"', '""') + '"'
                for fk in self.connection.execute(
                    f"PRAGMA foreign_key_list({quoted})"
                ).fetchall():
                    if str(fk[2]) == "auth_users":
                        column = str(fk[3])
                        qcol = '"' + column.replace('"', '""') + '"'
                        self.connection.execute(
                            f"DELETE FROM {quoted} WHERE {qcol}=?",
                            (int(user_id),),
                        )

            self.connection.execute(
                "DELETE FROM auth_users WHERE id=?",
                (int(user_id),),
            )
            self.connection.commit()
        except Exception:
            self.connection.rollback()
            raise

        return current

    def create_session(self,user_id:int,*,duration_hours:int=DEFAULT_HOURS,client_name:str="",remote_address:str="",user_agent:str="")->CreatedSession:
        user=self.get_user(user_id)
        if not user.enabled: raise InvalidCredentialsError("Konto użytkownika jest wyłączone.")
        hours=int(duration_hours)
        if not 1<=hours<=self.MAX_HOURS: raise IdentityError("Nieprawidłowy czas sesji.")
        now=datetime.now(timezone.utc); token=secrets.token_urlsafe(self.TOKEN_BYTES)
        cur=self.connection.execute("""INSERT INTO auth_sessions(user_id,token_hash,created_at,expires_at,last_seen_at,revoked_at,client_name,remote_address,user_agent)
        VALUES(?,?,?,?,?,'',?,?,?)""",(user_id,self._token_hash(token),now.isoformat(timespec="seconds"),(now+timedelta(hours=hours)).isoformat(timespec="seconds"),now.isoformat(timespec="seconds"),client_name,remote_address,user_agent))
        self.connection.commit(); return CreatedSession(token,self.get_session(cur.lastrowid),user)
    def get_session(self,session_id:int)->SessionIdentity:
        row=self.connection.execute("SELECT * FROM auth_sessions WHERE id=?",(int(session_id),)).fetchone()
        if row is None: raise SessionNotFoundError(f"Nie znaleziono sesji {session_id}.")
        return self._session(row)
    def _touch_session_best_effort(self, session_id: int) -> None:
        """Update session activity without making read-only Web requests fragile."""
        try:
            self.connection.execute(
                "UPDATE auth_sessions SET last_seen_at=? WHERE id=?",
                (self._now(), session_id),
            )
            self.connection.commit()
        except sqlite3.OperationalError as exc:
            try:
                self.connection.rollback()
            except sqlite3.Error:
                pass
            is_locked = "database is locked" in str(exc).lower()
            if not is_locked:
                raise

    def resolve_session(self,token:str,*,touch:bool=True)->tuple[SessionIdentity,UserIdentity]:
        row=self.connection.execute("""SELECT s.*,u.enabled AS user_enabled FROM auth_sessions s JOIN auth_users u ON u.id=s.user_id WHERE s.token_hash=?""",(self._token_hash(token),)).fetchone()
        if row is None or row["revoked_at"] or not row["user_enabled"] or datetime.fromisoformat(row["expires_at"])<=datetime.now(timezone.utc):
            raise InvalidCredentialsError("Sesja jest nieprawidłowa lub wygasła.")
        if touch:
            self._touch_session_best_effort(row["id"])
        return self.get_session(row["id"]),self.get_user(row["user_id"])
    def list_sessions(
        self,
        user_id: int,
        *,
        include_revoked: bool = False,
    ) -> list[SessionIdentity]:
        self.get_user(user_id)
        parameters: list[Any] = [int(user_id)]
        where = "WHERE user_id = ?"

        if not include_revoked:
            where += " AND revoked_at = '' AND expires_at > ?"
            parameters.append(self._now())

        rows = self.connection.execute(
            f"SELECT * FROM auth_sessions {where} "
            "ORDER BY last_seen_at DESC, id DESC",
            tuple(parameters),
        ).fetchall()

        return [self._session(row) for row in rows]

    def revoke_session(
        self,
        user_id: int,
        session_id: int,
    ) -> SessionIdentity:
        row = self.connection.execute(
            "SELECT * FROM auth_sessions "
            "WHERE id = ? AND user_id = ?",
            (int(session_id), int(user_id)),
        ).fetchone()
        if row is None:
            raise SessionNotFoundError(
                f"Nie znaleziono sesji {session_id}."
            )
        self.connection.execute(
            "UPDATE auth_sessions SET revoked_at = ? "
            "WHERE id = ? AND revoked_at = ''",
            (self._now(), int(session_id)),
        )
        self.connection.commit()
        return self.get_session(session_id)

    def revoke_user_sessions(
        self,
        user_id: int,
        *,
        except_session_id: int | None = None,
    ) -> int:
        self.get_user(user_id)
        now = self._now()
        if except_session_id is None:
            cursor = self.connection.execute(
                "UPDATE auth_sessions SET revoked_at = ? "
                "WHERE user_id = ? AND revoked_at = ''",
                (now, int(user_id)),
            )
        else:
            cursor = self.connection.execute(
                "UPDATE auth_sessions SET revoked_at = ? "
                "WHERE user_id = ? AND id <> ? AND revoked_at = ''",
                (now, int(user_id), int(except_session_id)),
            )
        self.connection.commit()
        return int(cursor.rowcount)

    def rotate_session(self, token: str) -> CreatedSession:
        session, user = self.resolve_session(token, touch=False)
        replacement = secrets.token_urlsafe(self.TOKEN_BYTES)
        self.connection.execute(
            "UPDATE auth_sessions SET token_hash = ?, last_seen_at = ? "
            "WHERE id = ?",
            (
                self._token_hash(replacement),
                self._now(),
                session.id,
            ),
        )
        self.connection.commit()
        return CreatedSession(
            replacement,
            self.get_session(session.id),
            user,
        )

    def revoke_token(self,token:str)->SessionIdentity:
        row=self.connection.execute("SELECT id FROM auth_sessions WHERE token_hash=?",(self._token_hash(token),)).fetchone()
        if row is None: raise SessionNotFoundError("Nie znaleziono sesji.")
        now=self._now(); self.connection.execute("UPDATE auth_sessions SET revoked_at=? WHERE id=? AND revoked_at=''",(now,row["id"])); self.connection.commit()
        return self.get_session(row["id"])
    @staticmethod
    def _user(row)->UserIdentity:
        return UserIdentity(int(row["id"]),row["username"],row["display_name"],row["role"],bool(row["enabled"]),bool(row["must_change_password"]),row["created_at"],row["updated_at"],row["last_login_at"] or "")
    @staticmethod
    def _session(row)->SessionIdentity:
        return SessionIdentity(int(row["id"]),int(row["user_id"]),row["created_at"],row["expires_at"],row["last_seen_at"],row["revoked_at"] or "",row["client_name"] or "",row["remote_address"] or "",row["user_agent"] or "")
