#!/usr/bin/env python3
import os
import sys
import secrets
import requests
import json
import hmac
import hashlib
import random
import string
import time
import uuid
import ipaddress
import threading
import subprocess
from datetime import datetime
from flask import Flask, request, jsonify

try:
    from Crypto.Cipher import AES as _AesLib
    from Crypto.Util.Padding import pad as _AesPad
    def AesEncrypt(PlainBytes):
        return _AesLib.new(AesKey, _AesLib.MODE_CBC, AesIv).encrypt(_AesPad(PlainBytes, _AesLib.block_size))
except ImportError:
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives import padding as _CryptoPadding
    from cryptography.hazmat.backends import default_backend
    def AesEncrypt(PlainBytes):
        Padder = _CryptoPadding.PKCS7(128).padder()
        Padded = Padder.update(PlainBytes) + Padder.finalize()
        Encryptor = Cipher(algorithms.AES(AesKey), modes.CBC(AesIv), backend=default_backend()).encryptor()
        return Encryptor.update(Padded) + Encryptor.finalize()

import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

UserAgentWeb = "Mozilla/5.0 (Linux; Android 10; SM-G998B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/114.0.0.0 Mobile Safari/537.36"

ProxyList = [
    "45.38.107.97:6014:nyejuwqd:00jgietrhq7r",
    "198.23.243.226:6361:nyejuwqd:00jgietrhq7r",
    "38.154.185.97:6370:nyejuwqd:00jgietrhq7r",
    "191.96.254.138:6185:nyejuwqd:00jgietrhq7r",
    "198.46.161.42:5092:nyejuwqd:00jgietrhq7r",
    "64.137.10.153:5803:nyejuwqd:00jgietrhq7r",
    "104.164.49.38:7693:nyejuwqd:00jgietrhq7r",
    "23.26.71.145:5628:nyejuwqd:00jgietrhq7r",
    "104.239.107.47:5699:nyejuwqd:00jgietrhq7r",
    "23.27.208.120:5830:nyejuwqd:00jgietrhq7r",
    "45.38.107.97:6014:iicxyhvm:nl9sjxa0i9ys",
    "198.23.243.226:6361:iicxyhvm:nl9sjxa0i9ys",
    "38.154.185.97:6370:iicxyhvm:nl9sjxa0i9ys",
    "191.96.254.138:6185:iicxyhvm:nl9sjxa0i9ys",
    "198.46.161.42:5092:iicxyhvm:nl9sjxa0i9ys",
    "64.137.10.153:5803:iicxyhvm:nl9sjxa0i9ys",
    "104.164.49.38:7693:iicxyhvm:nl9sjxa0i9ys",
    "23.26.71.145:5628:iicxyhvm:nl9sjxa0i9ys",
    "104.239.107.47:5699:iicxyhvm:nl9sjxa0i9ys",
    "23.27.208.120:5830:iicxyhvm:nl9sjxa0i9ys",
    "45.38.107.97:6014:ddvfwjif:lmzmkwrbtevh",
    "198.23.243.226:6361:ddvfwjif:lmzmkwrbtevh",
    "38.154.185.97:6370:ddvfwjif:lmzmkwrbtevh",
    "191.96.254.138:6185:ddvfwjif:lmzmkwrbtevh",
    "198.46.161.42:5092:ddvfwjif:lmzmkwrbtevh",
    "64.137.10.153:5803:ddvfwjif:lmzmkwrbtevh",
    "104.164.49.38:7693:ddvfwjif:lmzmkwrbtevh",
    "23.26.71.145:5628:ddvfwjif:lmzmkwrbtevh",
    "104.239.107.47:5699:ddvfwjif:lmzmkwrbtevh",
    "23.27.208.120:5830:ddvfwjif:lmzmkwrbtevh",
]

def GetRandomProxy() -> dict:
    Ip, Port, User, Pass = random.choice(ProxyList).split(":")
    Proxy = f"http://{User}:{Pass}@{Ip}:{Port}"
    return {"http": Proxy, "https": Proxy}


# ── Tor Management ──────────────────────────────────────────────
_TorProcess   = None
_TorStarted   = False
_TorLock      = threading.Lock()
_TorLastRotate = 0


def StartTor() -> bool:
    global _TorProcess, _TorStarted
    with _TorLock:
        if _TorStarted:
            return True
        try:
            print("[Tor] Starting Tor...")
            _TorProcess = subprocess.Popen(
                ["tor"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            time.sleep(6)
            _TorStarted = True
            print("[Tor] Started OK")
            return True
        except Exception as E:
            print(f"[Tor] Start failed: {E}")
            return False


def RotateTorIp() -> bool:
    global _TorLastRotate
    try:
        try:
            import stem
            from stem import Signal
            from stem.control import Controller
            with Controller.from_port(port=9051) as C:
                C.authenticate()
                C.signal(Signal.NEWNYM)
            _TorLastRotate = time.time()
            print("[Tor] IP rotated via stem")
            time.sleep(2)
            return True
        except Exception:
            subprocess.run(["pkill", "-HUP", "tor"], capture_output=True)
            _TorLastRotate = time.time()
            print("[Tor] IP rotated via SIGHUP")
            time.sleep(2)
            return True
    except Exception as E:
        print(f"[Tor] Rotate failed: {E}")
        return False


def GetTorProxy() -> dict:
    return {
        "http":  "socks5h://127.0.0.1:9050",
        "https": "socks5h://127.0.0.1:9050",
    }


def EnsureTorRotatedIfNeeded():
    """Rotate Tor IP if more than 10 seconds have passed since last rotation."""
    if time.time() - _TorLastRotate >= 10:
        RotateTorIp()


# Mode constants
MODE_DIRECT = "direct"
MODE_TOR    = "tor"
MODE_PROXY  = "proxy"

Region = "IND"
RegionHost = "loginbp.ppmainecoonghj.com"
ClientHost = "clientbp.freefireind.in"
GarenaConnectHost = "ffmconnect.live.gop.garenanow.com"
GarenaMsdkHost = "ffmmsdk.live.gop.garenanow.com"
ClientVersion = "1.134.14"
ClientVersionCode = "2019121269"
ReleaseVersion = "OB55"
UnityVersion = "2018.4.12f1"
AppId = 100067
ClientSecret = "2ee44819e9b4598845141067b281621874d0d5d7af9d8f7e00c1e54715b7d1e3"
PresetAvatarId = 102000007

AesKey = bytes([89, 103, 38, 116, 99, 37, 68, 69, 117, 104, 54, 37, 90, 99, 94, 56])
AesIv = bytes([54, 111, 121, 90, 68, 114, 50, 50, 69, 51, 121, 99, 104, 106, 77, 37])

DeviceCertHex = (
    '474752450101010067020000a6a42db7bc5516876af3d1ba4adc337bac558af0'
    '92eb3757d59d65c9323bba42c6593a48b74f33b2b5b3dc45cbd7ac02040db58f'
    '394045be4835213e12c35e5566445a5224f39d205fcf91c0e6bec797e7b3968a'
    'c00e90d7500b5865828a9d6f2091c3070f5319a130748e407ed57e6638974670a'
    'c045631b3d08c310cf1256cebcf1aed2d97d177534603d1c95d9c5d698340e79'
    '7e72aa7ecc67a33122e48b0dfda050a1649586aca5e979be1fd9d99f48cd8cf5'
    '9630e0ff60f67d4ed2ec4e5e7475970449a6c06329009ee0ce25678925876757'
    '81a31e4bb2774403b2f78e9811df2cb397fa602572266747704c6258077910902'
    'eb7420bcb4ab743d1610cddba9019e7867aaad3aa7ba9b04968064a409b66733'
    'f9f78c566a25ff478cba37a2ffe23203d4b05bceef826f174b0be7912d19432c'
    'c759325251fa094d70693fb672d6f9e799284081b3adb541dd8f27ef80dcf1e7'
    'f0ff30f2fd976659457ce41e175a2d6301b777981ccc16b9a8247abaab8de086'
    '7836c27de0146fe4d0e1fd39b86ba51f0b58601cfcbd7f6f3451fe4184b26ed4'
    '4ac2f6f7bb4ce5d9a80f88c2cbfe7553e5ab97c8b028ae16b4f70f037753b8c2'
    '29a6e5e9038fcbb9b4c2abb954894f8f2faf177bfdaab3b0ed537156633621d1'
    '6b62d58ba4ebe518997c33e2304976ba6af9df7e7e34302c7910ae559c7e3d20'
    'a30d71c14f85c0e86f26291bbf18c2d9dfe9a908592eea4523e6c1e5d9bb5abf'
    'bebfccd5c4e136f9be777723e932b06c029df5125191000c90fde62a8e5f8fce'
    'b28648f0c69ec3037d09302b2ade908a20dbd42761ca449b2743fc362649e162'
    '35769d9fbd7f87cd64972b58d69c0441abb5d22ddc6ed059f7ac1bdbfaef8c60'
    'e64631809c5e08c7cb4074c8ce6170d94b411604986be4ae163a'
)

RegionLangMap = {
    "IND": "hi", "BR": "pt", "US": "en", "ID": "id",
    "TH": "th", "VN": "vi", "ME": "ar", "PK": "ur",
    "BD": "bn", "TW": "zh", "CIS": "ru", "SAC": "es",
    "EUROPE": "fr", "RU": "ru", "SG": "ms", "NA": "en",
}

RegionIpCidrs = {
    "TW": ["1.160.0.0/12",    "36.224.0.0/12",   "114.24.0.0/12"],
    "VN": ["1.52.0.0/14",     "14.160.0.0/11",   "27.64.0.0/12"],
    "TH": ["1.46.0.0/15",     "27.55.0.0/16",    "49.228.0.0/15"],
    "BD": ["27.147.128.0/17", "37.111.192.0/19",  "103.220.220.0/22"],
    "ID": ["36.64.0.0/11",    "101.255.0.0/16",   "103.10.60.0/22"],
    "IND": ["1.6.0.0/15",      "1.38.0.0/15",      "14.96.0.0/15"],
    "ME": ["5.32.0.0/11",     "37.128.0.0/11",    "94.200.0.0/13"],
    "PK": ["39.32.0.0/11",    "103.22.0.0/16",    "111.68.0.0/14"],
    "BR": ["177.0.0.0/10",    "189.0.0.0/11",     "200.128.0.0/9"],
    "US": ["3.0.0.0/8",       "8.0.0.0/7",        "64.0.0.0/11"],
    "SAC": ["181.0.0.0/11",    "190.0.0.0/11",     "200.0.0.0/11"],
    "CIS": ["5.16.0.0/12",     "31.128.0.0/11",    "77.88.0.0/18"],
    "RU": ["5.16.0.0/12",     "31.128.0.0/11",    "77.88.0.0/18"],
    "EUROPE": ["2.16.0.0/13",     "31.0.0.0/12",      "82.0.0.0/12"],
    "SG": ["27.104.0.0/13",   "42.60.0.0/14",     "116.12.0.0/14"],
    "NA": ["3.0.0.0/8",       "8.0.0.0/7",        "64.0.0.0/11"],
}

FileLock = threading.Lock()


def PrintWarning(Message: str) -> None:
    print(f"[WARN] {Message}")


def GenerateRandomIp(TargetRegion: str) -> str:
    Cidrs = RegionIpCidrs.get(TargetRegion.upper(), ["203.113.0.0/16"])
    Cidr = random.choice(Cidrs)
    try:
        Network = ipaddress.IPv4Network(Cidr, strict=False)
        Offset = random.randint(1, Network.num_addresses - 2)
        return str(ipaddress.IPv4Address(int(Network.network_address) + Offset))
    except Exception:
        return "203.113.1.1"


def GetSpoofedIpHeaders(TargetRegion: str) -> dict:
    Ip = GenerateRandomIp(TargetRegion)
    return {"X-Forwarded-For": Ip, "X-Real-IP": Ip, "Client-IP": Ip}


def GenerateRandomMsdkUserAgent() -> str:
    DevicePool = [
        "ASUS_AI2401_A", "SM-G998B", "CPH2095", "Pixel 6",
        "OnePlus 9 Pro", "Xiaomi 13 Pro", "Redmi Note 10 Pro",
        "Moto G100", "OPPO Find X3", "Vivo X60 Pro", "Realme GT 5G",
    ]
    Device = random.choice(DevicePool)
    AndroidVer = random.choice(["9", "10", "11", "12", "13"])
    Lang = random.choice(["en", "hi", "id", "th"])
    Rgn = random.choice(["US", "IND", "ID", "TH"])
    return f"GarenaMSDK/4.0.44({Device} ;Android {AndroidVer};{Lang};{Rgn};app {ClientVersion} 2019121229;)"


def GenerateRandomNickname() -> str:
    Chars = string.ascii_lowercase + string.digits
    Suffix = "".join(random.choices(Chars, k=4))
    return f"vai_{Suffix}"


def GenerateHexPassword(HexLen: int = 64) -> str:
    return secrets.token_hex(HexLen // 2).upper()


def GenerateHmacSignature(JsonBody: str) -> str:
    return hmac.new(ClientSecret.encode(), JsonBody.encode(), hashlib.sha256).hexdigest()


def EncodeOpenIdXor(OriginalOpenId: str) -> str:
    KeyStream = [
        0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37, 0x30,
        0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31, 0x37,
        0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30, 0x31,
        0x37, 0x30, 0x30, 0x30, 0x30, 0x30, 0x32, 0x30,
    ]
    return ''.join(chr(ord(Ch) ^ KeyStream[i % len(KeyStream)]) for i, Ch in enumerate(OriginalOpenId))


def EncodeVarint(Value: int) -> bytes:
    if Value < 0:
        Value += 1 << 64
    Out = bytearray()
    while True:
        Byte = Value & 0x7F
        Value >>= 7
        if Value:
            Out.append(Byte | 0x80)
        else:
            Out.append(Byte)
            return bytes(Out)


def BuildProtoField(FieldNumber: int, Value) -> bytes:
    if isinstance(Value, bool):
        return EncodeVarint((FieldNumber << 3) | 0) + EncodeVarint(1 if Value else 0)
    if isinstance(Value, int):
        return EncodeVarint((FieldNumber << 3) | 0) + EncodeVarint(Value)
    if isinstance(Value, (str, bytes)):
        Data = Value.encode("utf-8") if isinstance(Value, str) else Value
        return EncodeVarint((FieldNumber << 3) | 2) + EncodeVarint(len(Data)) + Data
    if isinstance(Value, dict):
        Sub = AssembleProto(Value)
        return EncodeVarint((FieldNumber << 3) | 2) + EncodeVarint(len(Sub)) + Sub
    raise TypeError(f"Unsupported proto field type: {type(Value)}")


def AssembleProto(Fields: dict) -> bytes:
    Packet = b""
    Numbered = {}
    for Key, Val in Fields.items():
        try:
            Numbered[int(Key)] = Val
        except Exception:
            pass
    for FieldNum in sorted(Numbered):
        Val = Numbered[FieldNum]
        if isinstance(Val, list):
            for Item in Val:
                Packet += BuildProtoField(FieldNum, Item)
        else:
            Packet += BuildProtoField(FieldNum, Val)
    return Packet


def DecodeVarint(Data: bytes, Offset: int):
    Result = 0
    Shift = 0
    while Offset < len(Data):
        Byte = Data[Offset]
        Result |= (Byte & 0x7F) << Shift
        Offset += 1
        Shift  += 7
        if not (Byte & 0x80):
            return Result, Offset
    return None, Offset


def ParseProtoResponse(RawBytes: bytes) -> dict:
    Result = {}
    Index = 0
    try:
        while Index < len(RawBytes):
            Tag = RawBytes[Index]
            FieldNumber = Tag >> 3
            WireType = Tag & 7
            Index      += 1
            if WireType == 0:
                Value = 0
                Shift = 0
                while Index < len(RawBytes):
                    Byte = RawBytes[Index]
                    Index += 1
                    Value |= (Byte & 0x7F) << Shift
                    if not (Byte & 0x80):
                        break
                    Shift += 7
                Result[FieldNumber] = Value
            elif WireType == 2:
                Length = 0
                Shift = 0
                while Index < len(RawBytes):
                    Byte = RawBytes[Index]
                    Index += 1
                    Length |= (Byte & 0x7F) << Shift
                    if not (Byte & 0x80):
                        break
                    Shift += 7
                Result[FieldNumber] = RawBytes[Index:Index + Length]
                Index += Length
            elif WireType == 5:
                Result[FieldNumber] = RawBytes[Index:Index + 4]
                Index += 4
            elif WireType == 1:
                Result[FieldNumber] = RawBytes[Index:Index + 8]
                Index += 8
            else:
                break
    except Exception:
        pass
    return Result


def ExtractJwtFromLoginResponse(RawBytes: bytes):
    Offset = 0
    while Offset < len(RawBytes) - 1:
        JwtStart = RawBytes.find(b"\x42", Offset)
        if JwtStart < 0:
            break
        Length, After = DecodeVarint(RawBytes, JwtStart + 1)
        if Length is None:
            Offset = JwtStart + 1
            continue
        End = After + Length
        if End <= len(RawBytes) and RawBytes[After:After + 3] == b"eyJ":
            return RawBytes[After:End]
        Offset = JwtStart + 1
    return None


def BuildUnityRequestHeaders(Host: str, AuthBearer: str = "Bearer") -> dict:
    return {
        "X-Unity-Version": UnityVersion,
        "ReleaseVersion": ReleaseVersion,
        "Content-Type":    "application/x-www-form-urlencoded",
        "Authorization": AuthBearer,
        "Accept": "*/*",
        "Expect": "100-continue",
        "X-GA":            "v1 1",
        "X-GA-SV":         str(int(time.time())),
        "User-Agent":      f"UnityPlayer/{UnityVersion} (UnityWebRequest/1.0, libcurl/8.5.0-DEV)",
        "Host": Host,
        "Connection": "Keep-Alive",
        "Accept-Encoding": "deflate, gzip",
        **GetSpoofedIpHeaders(Region),
    }


def BuildMajorLoginProtoFields(AccessToken: str, OpenId: str) -> dict:
    return {
        3:   str(datetime.now())[:-7],
        4:   "free fire",
        5:   1,
        7:   ClientVersion,
        8:   "Android OS 9 / API-28 (PQ3B.190801.07131748/G9650ZHU2ARC6)",
        9:   "Handheld",
        10:  "Vodafone IN",
        11:  "WIFI",
        12:  1280,
        13:  720,
        14:  "240",
        15:  "x86-64 SSE3 SSE4.1 SSE4.2 AVX | 2865 | 4",
        16:  5955,
        17:  "Adreno (TM) 750",
        18:  "OpenGL ES 3.1 v1",
        19:  "Google|d5df42e5-0c87-4851-bc33-17b60073e3d1",
        20:  "47.31.82.151",
        21:  "en",
        22:  OpenId,
        23:  "4",
        24:  "Handheld",
        25:  "ROG ASUS_AI2401_A",
        26:  Region.upper(),
        29:  AccessToken,
        30:  1,
        41:  "Vodafone IN",
        42:  "WIFI",
        57:  "7428b253defc164018c604a1ebbfebdf",
        60:  90585,
        61:  85953,
        62:  2519,
        63:  728,
        64:  86907,
        65:  90585,
        66:  89819,
        67:  90585,
        73:  2,
        74:  "/data/app/com.garena.game.ffi-pd9tXaXOvmGU55DjELxImw==/lib/arm64",
        76:  3,
        77:  "dd9d4c174e0472d34b7fd34bd5924bc9|/data/app/com.garena.game.ffi-pd9tXaXOvmGU55DjELxImw==/base.apk",
        78:  3,
        79:  2,
        81:  "64",
        83:  ClientVersionCode,
        85:  3,
        86:  "OpenGLES2",
        87:  4095,
        88:  4,
        90:  "New Delhi",
        91:  "DL",
        92:  30163,
        93:  "android",
        94:  "KqsHT8cGk6mH4F8VZJzJjKaR+M0AAwbUrjh+xjaUzKSz0cjWMOJrp464k6eZ+FIb9Gz6k7xDgW0HvndecjMt8faPRCRngd0Pr8Kl8FCW+T7lnhKT",
        95:  111207,
        96:  '{"cur_rate":null,"support_etc2":false}',
        97:  1,
        98:  1,
        99:  "4",
        100: "4",
        102: "",
        104: 92118,
        105: 1,
        106: "https://dl-tata.freefireind.in/live/ABHotUpdates/|https://core-tata.freefireind.in/live/ABHotUpdates/|dff941d41e6e3a9e76f05ed71fdc8d87",
        107: "1.6168622e0868ddbd",
    }


def PostEncryptedProto(Session, JwtToken: str, Endpoint: str, Fields: dict):
    Url = f"https://{ClientHost}/{Endpoint}"
    Payload = AesEncrypt(AssembleProto(Fields))
    Headers = BuildUnityRequestHeaders(ClientHost, f"Bearer {JwtToken}")
    try:
        return Session.post(Url, headers=Headers, data=Payload, timeout=20, verify=False).status_code
    except Exception:
        return None


def FetchDataDomeCookie() -> str:
    Headers = {
        "User-Agent": UserAgentWeb,
        "Content-Type": "application/x-www-form-urlencoded",
        "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
        "Origin": "https://sso.garena.com",
        "Accept": "application/json, text/plain, */*",
        "Accept-Language": "en-US,en;q=0.9",
    }
    Payload = {
        "jsType": "le",
        "eventCounters": '{"mousemove":1,"click":1,"keydown":11}',
        "ddk": "AE3F04AD3F0D3A462481A337485081",
        "Referer": "https://sso.garena.com/universal/register?locale=en-SG",
        "request": "/universal/register?locale=en-SG",
        "responsePage": "origin",
        "ddv": "5.7.0",
    }
    Last = None
    for Attempt in range(1, 5):
        try:
            R = requests.post("https://datadome.garena.com/js/", data=Payload, headers=Headers, timeout=15)
            R.raise_for_status()
            Result = R.json()
        except Exception as E:
            Last = E
            time.sleep(1.5 * Attempt)
            continue
        if Result.get("status") == 200 and Result.get("cookie"):
            for Part in Result["cookie"].split(";"):
                if "datadome=" in Part:
                    Dd = Part.replace("datadome=", "").strip()
                    if Dd:
                        return Dd
        Last = Result
        time.sleep(1.5 * Attempt)
    raise RuntimeError(f"DataDome failed: {Last}")


def FetchDataDomeCookiesParallel(Count: int) -> list:
    CookieList = [None] * Count

    def Worker(Index):
        try:
            Dd = FetchDataDomeCookie()
            CookieList[Index] = Dd
            print(f"DataDome [{Index + 1}] => {Dd[:40]}...")
        except Exception as E:
            print(f"DataDome [{Index + 1}] => FAILED: {E}")

    Threads = [threading.Thread(target=Worker, args=(I,)) for I in range(Count)]
    for T in Threads:
        T.start()
    for T in Threads:
        T.join()
    return CookieList


def GuestRegister(Session, Password: str, DdCookie: str = None):
    Url = f"https://{GarenaConnectHost}/api/v2/oauth/guest:register"
    Body = json.dumps({"app_id": AppId, "client_type": 2, "password": Password, "source": 2}, separators=(',', ':'))
    Sig = GenerateHmacSignature(Body)

    Tiers = [MODE_DIRECT, MODE_TOR, MODE_PROXY]
    TierIndex = 0
    MaxAttempts = 12

    for Attempt in range(1, MaxAttempts + 1):
        Mode = Tiers[min(TierIndex, 2)]

        # Setup proxy for this mode
        if Mode == MODE_TOR:
            if not _TorStarted:
                StartTor()
            EnsureTorRotatedIfNeeded()
            Proxies = GetTorProxy()
        elif Mode == MODE_PROXY:
            Proxies = GetRandomProxy()
            ProxyIp = list(Proxies.values())[0].split("@")[-1]
            print(f"  [GuestRegister] attempt {Attempt} mode=proxy => {ProxyIp}")
        else:
            Proxies = None
            print(f"  [GuestRegister] attempt {Attempt} mode=direct")

        Headers = {
            "User-Agent":      GenerateRandomMsdkUserAgent(),
            "Authorization": f"Signature {Sig}",
            "Accept": "application/json",
            "Content-Type":    "application/json; charset=utf-8",
            "Connection": "Keep-Alive",
            "Accept-Encoding": "gzip",
        }
        if DdCookie:
            Headers["Cookie"] = f"datadome={DdCookie}"

        try:
            Resp = Session.post(Url, headers=Headers, data=Body,
                                timeout=20, verify=False, proxies=Proxies)

            if Resp.status_code == 429:
                PrintWarning(f"GuestRegister 429 on {Mode} (attempt {Attempt}) — escalating tier")
                # Rotate Tor IP if currently on Tor
                if Mode == MODE_TOR:
                    RotateTorIp()
                # Always escalate tier on 429
                TierIndex += 1
                # Refresh DataDome
                try:
                    DdCookie = FetchDataDomeCookie()
                    print(f"  DataDome Refreshed => {DdCookie[:40]}...")
                except Exception as E:
                    PrintWarning(f"  DataDome refresh failed: {E}")
                time.sleep(1.5)
                continue

            if Resp.status_code != 200:
                PrintWarning(f"GuestRegister HTTP {Resp.status_code} on {Mode} — retrying next tier")
                TierIndex += 1
                time.sleep(1)
                continue

            Uid = Resp.json().get("data", {}).get("uid")
            if not Uid:
                PrintWarning("GuestRegister returned no UID")
                return None
            print(f"  [GuestRegister] OK via {Mode} => uid={Uid}")
            return Uid

        except Exception as E:
            PrintWarning(f"GuestRegister error on {Mode} attempt {Attempt}: {E}")
            TierIndex += 1
            time.sleep(1)
            continue

    PrintWarning("GuestRegister gave up after all tiers")
    return None


def GrantAccessToken(Session, Uid, Password: str, DdCookie: str = None):
    Url = "https://ffmconnect.live.gop.garenanow.com/oauth/guest/token/grant"
    FormData = {
        "uid": str(Uid),
        "password": Password,
        "response_type": "token",
        "client_id": str(AppId),
        "client_secret": ClientSecret,
        "client_type": "2",
    }

    Tiers = [MODE_DIRECT, MODE_TOR, MODE_PROXY]
    TierIndex = 0
    MaxAttempts = 12

    for Attempt in range(1, MaxAttempts + 1):
        Mode = Tiers[min(TierIndex, 2)]

        if Mode == MODE_TOR:
            if not _TorStarted:
                StartTor()
            EnsureTorRotatedIfNeeded()
            Proxies = GetTorProxy()
        elif Mode == MODE_PROXY:
            Proxies = GetRandomProxy()
            ProxyIp = list(Proxies.values())[0].split("@")[-1]
            print(f"  [GrantAccessToken] attempt {Attempt} mode=proxy => {ProxyIp}")
        else:
            Proxies = None
            print(f"  [GrantAccessToken] attempt {Attempt} mode=direct")

        Headers = {
            "User-Agent":      GenerateRandomMsdkUserAgent(),
            "Accept": "application/json",
            "Content-Type":    "application/x-www-form-urlencoded",
            "Connection": "Keep-Alive",
            "Accept-Encoding": "gzip",
        }
        if DdCookie:
            Headers["Cookie"] = f"datadome={DdCookie}"

        try:
            Resp = Session.post(Url, headers=Headers, data=FormData,
                                timeout=20, verify=False, proxies=Proxies)

            if Resp.status_code == 429:
                PrintWarning(f"GrantAccessToken 429 on {Mode} (attempt {Attempt}) — escalating tier")
                if Mode == MODE_TOR:
                    RotateTorIp()
                TierIndex += 1
                try:
                    DdCookie = FetchDataDomeCookie()
                    print(f"  DataDome Refreshed => {DdCookie[:40]}...")
                except Exception as E:
                    PrintWarning(f"  DataDome refresh failed: {E}")
                time.sleep(1.5)
                continue

            if Resp.status_code != 200:
                PrintWarning(f"GrantAccessToken HTTP {Resp.status_code} on {Mode} — retrying next tier")
                TierIndex += 1
                time.sleep(1)
                continue

            RespBody = Resp.json()
            Data = RespBody.get("data", RespBody)
            if not Data.get("open_id") or not Data.get("access_token"):
                PrintWarning(f"GrantAccessToken missing fields: {RespBody}")
                return None
            print(f"  [GrantAccessToken] OK via {Mode}")
            return Data

        except Exception as E:
            PrintWarning(f"GrantAccessToken error on {Mode} attempt {Attempt}: {E}")
            TierIndex += 1
            time.sleep(1)
            continue

    PrintWarning("GrantAccessToken gave up after all tiers")
    return None


def MajorRegister(Session, AccessToken: str, OpenId: str, Nickname: str):
    Url = f"https://{RegionHost}/MajorRegister"
    RegionLang = RegionLangMap.get(Region.upper(), "en")
    EncodedId = EncodeOpenIdXor(OpenId)
    Field14 = EncodedId.encode("latin1", errors="ignore")

    ProtoFields = {
        1:  Nickname,
        2:  AccessToken,
        3:  OpenId,
        5:  PresetAvatarId,
        6:  4,
        7:  1,
        13: 1,
        14: Field14,
        15: RegionLang,
        16: 1,
        17: 1,
        20: ClientVersion,
        21: 1,
        22: bytes.fromhex(DeviceCertHex),
    }
    Payload = AesEncrypt(AssembleProto(ProtoFields))
    Headers = BuildUnityRequestHeaders(RegionHost)
    try:
        Response = Session.post(Url, headers=Headers, data=Payload, timeout=20, verify=False)
        if Response.status_code == 200:
            Parsed = ParseProtoResponse(Response.content)
            AccountId = None
            if Parsed and 3 in Parsed:
                AccountId = Parsed[3]
                if isinstance(AccountId, bytes):
                    try:
                        AccountId = AccountId.decode()
                    except Exception:
                        AccountId = AccountId.hex()
            return {"name": Nickname, "account_id": str(AccountId) if AccountId else None}
        PrintWarning(f"MajorRegister failed — HTTP {Response.status_code}")
        return None
    except Exception as Error:
        PrintWarning(f"MajorRegister error: {Error}")
        return None


def ChooseNewbieType(Session, AccountId: str) -> bool:
    if not AccountId:
        return False
    Url = f"https://{RegionHost}/ChooseNewbieChoice"
    Payload = AesEncrypt(AssembleProto({1: int(AccountId), 2: 1, 3: 3}))
    Headers = BuildUnityRequestHeaders(RegionHost)
    try:
        Response = Session.post(Url, headers=Headers, data=Payload, timeout=20, verify=False)
        return Response.status_code == 200
    except Exception:
        return False


def MajorLogin(Session, AccessToken: str, OpenId: str):
    Url = f"https://{RegionHost}/MajorLogin"
    Payload = AesEncrypt(AssembleProto(BuildMajorLoginProtoFields(AccessToken, OpenId)))
    Headers = BuildUnityRequestHeaders(RegionHost)
    try:
        Response = Session.post(Url, headers=Headers, data=Payload, timeout=20, verify=False)
        if Response.status_code == 200:
            JwtBytes = ExtractJwtFromLoginResponse(Response.content)
            if JwtBytes is None:
                Text = Response.text
                JwtStart = Text.find("eyJ")
                if JwtStart != -1:
                    JwtStr = Text[JwtStart:]
                    Dot2 = JwtStr.find(".", JwtStr.find(".") + 1)
                    if Dot2 != -1:
                        JwtBytes = JwtStr[:Dot2 + 44].encode("utf-8", "replace")
            Jwt = JwtBytes.decode("utf-8", "replace") if JwtBytes else None
            return Jwt, None
    except Exception:
        pass
    return None, None


def ChooseRegion(Session, JwtToken: str) -> bool:
    Url = f"https://{RegionHost}/ChooseRegion"
    Payload = AesEncrypt(AssembleProto({1: Region.upper()}))
    Headers = BuildUnityRequestHeaders(RegionHost, f"Bearer {JwtToken}")
    try:
        Response = Session.post(Url, headers=Headers, data=Payload, timeout=20, verify=False)
        return Response.status_code == 200
    except Exception:
        return False


def GetLoginData(Session, JwtToken: str, AccessToken: str, OpenId: str):
    Url = f"https://{ClientHost}/GetLoginData"
    Payload = AesEncrypt(AssembleProto(BuildMajorLoginProtoFields(AccessToken, OpenId)))
    Headers = BuildUnityRequestHeaders(ClientHost, f"Bearer {JwtToken}")
    try:
        Response = Session.post(Url, headers=Headers, data=Payload, timeout=20, verify=False)
        if Response.status_code == 200:
            return ParseProtoResponse(Response.content)
    except Exception:
        pass
    return None


def SetAntiAddictionAge(Session, JwtToken: str) -> bool:
    return PostEncryptedProto(Session, JwtToken, "SetAntiAddictionAgeState", {1: 3}) == 200


def GiveNewbieRoles(Session, JwtToken: str) -> bool:
    return PostEncryptedProto(Session, JwtToken, "GiveAccountNewbieRoles", {1: 3}) == 200


def SelectPresetLoadout(Session, JwtToken: str) -> bool:
    Fields = {
        6: {1: {1: 1, 2: PresetAvatarId,
                3: [{2: 706}, {1: 1}, {1: 2}, {1: 3}],
                6: "PRESET 1"}},
        11: 1,
    }
    return PostEncryptedProto(Session, JwtToken, "SelectPresetLoadout", Fields) == 200


def CreateOneAccount(Results: list, Lock: threading.Lock, CustomName: str = None, DdCookie: str = None):
    Session = requests.Session()
    Password = GenerateHexPassword()

    Uid = GuestRegister(Session, Password, DdCookie)
    if not Uid:
        return

    TokenData = GrantAccessToken(Session, Uid, Password, DdCookie)
    if not TokenData:
        return
    OpenId = str(TokenData["open_id"])
    AccessToken = TokenData["access_token"]
    RefreshToken = TokenData.get("refresh_token")

    if CustomName:
        Suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=4))
        Nickname = f"{CustomName}_{Suffix}"
    else:
        Nickname = GenerateRandomNickname()

    RegisterResult = MajorRegister(Session, AccessToken, OpenId, Nickname)
    if not RegisterResult:
        return
    AccountId = RegisterResult.get("account_id")

    if AccountId:
        ChooseNewbieType(Session, AccountId)

    FirstJwt, _ = MajorLogin(Session, AccessToken, OpenId)

    if FirstJwt:
        ChooseRegion(Session, FirstJwt)
        SecondJwt, _ = MajorLogin(Session, AccessToken, OpenId)
        FinalJwt = SecondJwt if SecondJwt else FirstJwt
    else:
        FinalJwt = None

    LoginData = GetLoginData(Session, FinalJwt, AccessToken, OpenId) if FinalJwt else None

    GameServer = None
    ChatServer = None
    if LoginData:
        # Field 1 = AccountUID (uint64)
        if 1 in LoginData:
            RawId = LoginData[1]
            if isinstance(RawId, int) and RawId > 0:
                AccountId = str(RawId)
            elif isinstance(RawId, bytes):
                try:
                    AccountId = str(int.from_bytes(RawId, "little"))
                except Exception:
                    pass

        # Field 14 = Online_IP_Port (game server)
        if 14 in LoginData:
            Raw = LoginData[14]
            GameServer = Raw.decode("utf-8", "ignore") if isinstance(Raw, bytes) else str(Raw)

        # Field 32 = AccountIP_Port (chat/account server)
        if 32 in LoginData:
            Raw = LoginData[32]
            ChatServer = Raw.decode("utf-8", "ignore") if isinstance(Raw, bytes) else str(Raw)

    if FinalJwt:
        P1 = threading.Thread(target=SetAntiAddictionAge, args=(Session, FinalJwt))
        P2 = threading.Thread(target=GiveNewbieRoles, args=(Session, FinalJwt))
        P3 = threading.Thread(target=SelectPresetLoadout, args=(Session, FinalJwt))
        P1.start(); P2.start(); P3.start()
        P1.join(); P2.join(); P3.join()

    AccountEntry = {
        "uid": str(Uid),
        "pass": Password,
        "name": Nickname,
        "ingame_id": str(AccountId) if AccountId else None,
        "region": Region.upper(),
        "open_id": OpenId,
        "access_token": AccessToken,
        "refresh_token": RefreshToken,
        "jwt": FinalJwt,
        "game_server": GameServer,
        "chat_server": ChatServer,
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }

    with Lock:
        Results.append(AccountEntry)
        print(f"Generated => {Nickname}")


app = Flask(__name__)


@app.route("/gen", methods=["GET"])
def GenAccounts():
    Name = request.args.get("name") or None
    try:
        Count = int(request.args.get("count", 1))
        if Count < 1 or Count > 100:
            return jsonify({"error": "count must be between 1 and 20"}), 400
    except ValueError:
        return jsonify({"error": "invalid count"}), 400

    Results = []
    Lock = threading.Lock()

    Cookies = FetchDataDomeCookiesParallel(Count)
    Threads = [
        threading.Thread(target=CreateOneAccount, args=(Results, Lock, Name, Cookies[I]))
        for I in range(Count)
    ]
    for T in Threads:
        T.start()
    for T in Threads:
        T.join()

    Accounts = []
    for Acc in Results:
        Accounts.append({
            "uid":          Acc.get("uid"),
            "password":     Acc.get("pass"),
            "open_id":      Acc.get("open_id"),
            "access_token": Acc.get("access_token"),
            "refresh_token":Acc.get("refresh_token"),
            "jwt":          Acc.get("jwt"),
            "game_server":  Acc.get("game_server"),
            "name":         Acc.get("name"),
            "ingame_id":    Acc.get("ingame_id"),
            "region":       Acc.get("region"),
        })

    return jsonify({
        "generated": len(Accounts),
        "requested": Count,
        "accounts":  Accounts,
    })


if __name__ == "__main__":
    print("[*] Starting Tor on startup...")
    if StartTor():
        print("[*] Tor ready")
    else:
        print("[!] Tor failed to start — will retry when needed")
    app.run(host="0.0.0.0", port=5001, debug=False)
