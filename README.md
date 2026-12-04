# Linux UniKey

Fork của [ibus-unikey](https://github.com/vn-input/ibus-unikey), dùng lõi xử lý tiếng Việt mã nguồn mở của UniKey. Bản này tập trung sửa độ trễ, mất chữ và lỗi autocomplete khi gõ tiếng Việt trên Ubuntu X11.

## Điểm khác biệt

- Gõ trực tiếp vào ứng dụng, không dùng chuỗi preedit bị bôi đen hoặc gạch chân.
- Chuyển ASCII, Backspace và ký tự tiếng Việt qua cùng luồng sự kiện IBus để giữ đúng thứ tự khi ứng dụng lag.
- Dùng layout XKB riêng cho 134 ký tự tiếng Việt; không dùng clipboard. LibreOffice dùng `CommitText` và xóa surrounding text để tương thích VCL.
- Sửa lỗi Chrome omnibox mất chữ đầu, nhân đôi chữ đầu và sai dấu khi autocomplete xuất hiện.
- Giữ trạng thái UniKey qua các `reset`/`focus` phát sinh trong lúc Chrome và GTK nhận ký tự.
- Tự động viết hoa đầu câu và sau `.`, `!`, `?`, Enter; bật/tắt được trong phần cài đặt.
- Nhấn hai lần dấu cách sau một từ để đổi thành `. ` như bàn phím macOS.
- Tự phục hồi từ tiếng Anh bị Telex đặt dấu khi bật cả kiểm tra chính tả và phục hồi từ không phải tiếng Việt.
- Hỗ trợ Telex, VNI và các tùy chọn có sẵn của ibus-unikey.

## Tương thích

Trong nguồn nhập UniKey, nhấn rồi thả `Ctrl+Shift` để bật/tắt xử lý tiếng Việt. Biểu tượng nguồn nhập vẫn là VI; `Super+Space` chuyển nguồn EN/VI của GNOME. Tổ hợp `Ctrl+Shift` kèm phím khác không đổi chế độ.

Ô đổi tên của Desktop (DING/GJS), Files (Nautilus), Nemo, Thunar, Caja và PCManFM dùng preedit chuẩn để phím không lọt ra chức năng tìm kiếm. Từ đang ghép dấu có thể gạch chân; Enter xác nhận tên tiếng Việt. Nhận diện app ưu tiên cửa sổ có focus bàn phím, kể cả popup Desktop.

Engine nạp lại cấu hình khi IBus kích hoạt và kiểm tra layout trước khi phát phím để phục hồi khi layout bị đổi trong lúc đang gõ.

Đã kiểm tra trên Ubuntu 22.04, GNOME Xorg, IBus, Google Chrome và ứng dụng GTK 3.

LibreOffice tự dùng đường phát chữ tức thời riêng vì VCL không xử lý đầy đủ phím IBus tổng hợp. Gõ dấu và Backspace không cần preedit. Riêng chuyển hai dấu cách thành `. ` tạm không áp dụng trong LibreOffice để tránh xóa nhầm chữ.

Wayland chưa được hỗ trợ. Layout phát Unicode hiện dùng XKB và keycode X11 dành riêng. Chọn phiên đăng nhập **Ubuntu on Xorg** trước khi dùng.

Chỉ bật một bộ gõ tiếng Việt. Tắt hoặc gỡ ibus-unikey bản Ubuntu, IBus Bamboo, Fcitx/Fcitx5 hay engine tiếng Việt khác để tránh nhận một phím hai lần.

## Cài đặt

```bash
sudo apt update
sudo apt install build-essential cmake pkg-config gettext ibus libibus-1.0-dev libgtk-3-dev libx11-dev

git clone https://github.com/thientranvan/linux_unikey.git
cd linux_unikey

cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j"$(nproc)"
sudo cmake --install build

gsettings set org.freedesktop.ibus.engine.unikey direct-forward true
ibus-daemon --replace --cache=refresh --panel disable --xim --daemonize
sleep 1
ibus engine Unikey
```

Mở **Settings → Keyboard → Input Sources**, thêm **Vietnamese (Unikey)** nếu engine chưa xuất hiện trong danh sách.

Kiểm tra chế độ gõ trực tiếp:

```bash
gsettings get org.freedesktop.ibus.engine.unikey direct-forward
```

Kết quả cần là `true`.

Bật hoặc tắt tự động viết hoa:

```bash
gsettings set org.freedesktop.ibus.engine.unikey auto-capitalize true
gsettings set org.freedesktop.ibus.engine.unikey auto-capitalize false
```

Bật dấu chấm bằng hai dấu cách và phục hồi từ tiếng Anh:

```bash
gsettings set org.freedesktop.ibus.engine.unikey double-space-period true
gsettings set org.freedesktop.ibus.engine.unikey spell-check true
gsettings set org.freedesktop.ibus.engine.unikey auto-restore-non-vn true
```

## Cập nhật

```bash
git pull --ff-only
cmake --build build -j"$(nproc)"
sudo cmake --install build
ibus-daemon --replace --cache=refresh --panel disable --xim --daemonize
sleep 1
ibus engine Unikey
```

## Kiểm tra

Test GTK mô phỏng ứng dụng đứng 500 ms trong lúc nhận phím:

```bash
sudo apt install python3-gi gir1.2-gtk-3.0
tests/gtk_forward_smoke.py
```

Test ô nhiều dòng, gedit và LibreOffice (tạm ngừng gõ khi test chiếm focus):

```bash
SMOKE_TEXT_VIEW=true python3 tests/gtk_forward_smoke.py
python3 tests/editor_smoke.py gedit
python3 tests/editor_smoke.py libreoffice
SMOKE_KEY_DELAY=0.001 python3 tests/editor_smoke.py libreoffice
python3 tests/editor_smoke.py nautilus
SMOKE_RENAME_FILE=true SMOKE_EXPECTED='con mèo mà trèo cây cau.txt' python3 tests/editor_smoke.py nautilus
python3 tests/desktop_rename_smoke.py
SMOKE_RENAME_FILE=true python3 tests/desktop_rename_smoke.py
```

Test editor mở tài liệu riêng; LibreOffice dùng profile tạm.
Test đổi tên chỉ tạo và dọn file/thư mục rỗng tạm. Test Desktop cần `python3-pyatspi` và extension DING đang chạy.

Test Chrome omnibox cần Chrome đang chạy và các công cụ X11:

```bash
sudo apt install xclip x11-utils
python3 tests/chrome_omnibox_smoke.py
```

Kết quả mặc định:

```text
con mèo mà trèo cây cau hỏi thăm chú chuột đi đâu vắng nhà
```

Các ca hồi quy chữ đầu:

```bash
FIRST_KEY_DELAY=1 SMOKE_SEQUENCE='nawngs' SMOKE_EXPECTED='nắng' python3 tests/chrome_omnibox_smoke.py
FIRST_KEY_DELAY=1 SMOKE_SEQUENCE='awn gif truwa nay' SMOKE_EXPECTED='ăn gì trưa nay' python3 tests/chrome_omnibox_smoke.py
FIRST_KEY_DELAY=1 SMOKE_SEQUENCE='awngs' SMOKE_EXPECTED='ắng' python3 tests/chrome_omnibox_smoke.py
```

Test tự phục hồi khi Ubuntu làm lệch layout XKB:

```bash
SMOKE_RESET_XKB=true python3 tests/chrome_omnibox_smoke.py
```

Test tự động viết hoa:

```bash
SMOKE_AUTO_CAPITALIZE=true SMOKE_SEQUENCE='awn gif. con meof. hoir thawm' SMOKE_EXPECTED='Ăn gì. Con mèo. Hỏi thăm' tests/gtk_forward_smoke.py
```

## Cấu trúc chính

- `ukengine/`: lõi xử lý UniKey.
- `src/engine.cpp`: engine IBus và đường phát phím trực tiếp.
- `data/xkb/symbols/unikey`: ánh xạ XKB cho ký tự tiếng Việt.
- `tests/`: smoke test Chrome và GTK.

## Giấy phép

Mã dự án dùng [GPL-3.0](LICENSE). Lõi nhúng trong `ukengine/` giữ giấy phép và thông báo bản quyền riêng tại [ukengine/LICENSE](ukengine/LICENSE).
