import serial, time
s = serial.Serial('/dev/rplidar', 115200, timeout=1.0)
s.setDTR(False)
time.sleep(0.5)
s.write(b'\xA5\x20')
time.sleep(1.2)
data = s.read(8192)[7:]
s.write(b'\xA5\x25')
s.close()
ok = reject = invalid = withS = 0
total = len(data) // 5
for k in range(total):
    b = data[5*k:5*k+5]
    quality = b[0] >> 2
    s_flag, inv = b[0] & 1, (b[0] >> 1) & 1
    chk = b[1] & 1
    dist = b[3] | (b[4] << 8)
    valid = (s_flag != inv) and (chk == 1)
    if not valid:
        reject += 1
        continue
    if s_flag:
        withS += 1
    if quality == 0 or dist == 0:
        continue
    ok += 1
print(f"样本 {total} | 合格 {ok} | reject {reject} | S标志 {withS}")
print("头20:", data[:20].hex(' '))
