//go:build windows

// Family Time Guard 1.3 native installer, updater, diagnostics and uninstaller.
package main

import (
	"archive/zip"
	"bytes"
	"crypto/ecdsa"
	"crypto/elliptic"
	"crypto/hmac"
	"crypto/rand"
	"crypto/sha256"
	"crypto/tls"
	"crypto/x509"
	"crypto/x509/pkix"
	_ "embed"
	"encoding/base64"
	"encoding/hex"
	"encoding/json"
	"encoding/pem"
	"errors"
	"fmt"
	"io"
	"math/big"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strings"
	"sync"
	"syscall"
	"time"
	"unicode/utf16"
	"unsafe"
)

//go:embed payload.zip
var payload []byte

const (
	version = "1.3.1"

	pythonURL    = "https://www.python.org/ftp/python/3.13.16/python-3.13.16-embed-amd64.zip"
	pythonSHA256 = "97dae5274cc54867065e8d5a3226e48c35017ed332a0fdb0e27d5b5821961297"

	wsOverlappedWindow = 0x00CF0000
	wsVisible          = 0x10000000
	wsChild            = 0x40000000
	wsTabStop          = 0x00010000
	wsBorder           = 0x00800000
	wsVScroll          = 0x00200000
	esAutoHScroll      = 0x0080
	esPassword         = 0x0020
	esMultiline        = 0x0004
	esAutoVScroll      = 0x0040
	esReadOnly         = 0x0800
	bsDefaultPush      = 0x00000001

	wmCreate    = 0x0001
	wmDestroy   = 0x0002
	wmClose     = 0x0010
	wmCommand   = 0x0111
	wmSetFont   = 0x0030
	wmSetStatus = 0x8001

	swShow         = 5
	colorWindow    = 5
	defaultGuiFont = 17
	idInstall      = 201
	idDiagnose     = 202
	idOpen         = 203
	idExit         = 204
	idCredentials  = 205
	idUninstall    = 206
	mbYesNo        = 0x00000004
	mbIconWarning  = 0x00000030
	mbIconInfo     = 0x00000040
	idYes          = 6
)

var (
	user32   = syscall.NewLazyDLL("user32.dll")
	shell32  = syscall.NewLazyDLL("shell32.dll")
	kernel32 = syscall.NewLazyDLL("kernel32.dll")
	gdi32    = syscall.NewLazyDLL("gdi32.dll")

	procRegisterClassEx     = user32.NewProc("RegisterClassExW")
	procCreateWindowEx      = user32.NewProc("CreateWindowExW")
	procDefWindowProc       = user32.NewProc("DefWindowProcW")
	procGetMessage          = user32.NewProc("GetMessageW")
	procTranslateMessage    = user32.NewProc("TranslateMessage")
	procDispatchMessage     = user32.NewProc("DispatchMessageW")
	procPostQuitMessage     = user32.NewProc("PostQuitMessage")
	procDestroyWindow       = user32.NewProc("DestroyWindow")
	procShowWindow          = user32.NewProc("ShowWindow")
	procUpdateWindow        = user32.NewProc("UpdateWindow")
	procPostMessage         = user32.NewProc("PostMessageW")
	procSendMessage         = user32.NewProc("SendMessageW")
	procSetWindowText       = user32.NewProc("SetWindowTextW")
	procGetWindowText       = user32.NewProc("GetWindowTextW")
	procGetWindowTextLength = user32.NewProc("GetWindowTextLengthW")
	procEnableWindow        = user32.NewProc("EnableWindow")
	procMessageBox          = user32.NewProc("MessageBoxW")
	procLoadCursor          = user32.NewProc("LoadCursorW")
	procShellExecute        = shell32.NewProc("ShellExecuteW")
	procIsUserAnAdmin       = shell32.NewProc("IsUserAnAdmin")
	procGetModuleHandle     = kernel32.NewProc("GetModuleHandleW")
	procGetStockObject      = gdi32.NewProc("GetStockObject")

	mainWnd        uintptr
	childEdit      uintptr
	loginEdit      uintptr
	passwordEdit   uintptr
	confirmEdit    uintptr
	logEdit        uintptr
	installBtn     uintptr
	diagnoseBtn    uintptr
	credentialsBtn uintptr
	uninstallBtn   uintptr
	hasExisting    bool
	busy           bool
	uiStatus       string
	uiMu           sync.Mutex
	wndProcCB      uintptr
)

type point struct{ X, Y int32 }
type message struct {
	HWND    uintptr
	Msg     uint32
	Padding uint32
	WParam  uintptr
	LParam  uintptr
	Time    uint32
	Pt      point
	Private uint32
}
type wndClassEx struct {
	Size       uint32
	Style      uint32
	WndProc    uintptr
	ClsExtra   int32
	WndExtra   int32
	Instance   uintptr
	Icon       uintptr
	Cursor     uintptr
	Background uintptr
	MenuName   *uint16
	ClassName  *uint16
	IconSmall  uintptr
}

type passwordHash struct {
	SaltB64    string `json:"salt_b64"`
	HashB64    string `json:"hash_b64"`
	Iterations int    `json:"iterations"`
}

type settings struct {
	ChildUser     string       `json:"child_username"`
	AdminUser     string       `json:"admin_username,omitempty"`
	Port          int          `json:"port"`
	HostExe       string       `json:"host_exe,omitempty"`
	AdminPassword passwordHash `json:"admin_password"`
}

func wide(value string) *uint16 {
	pointer, _ := syscall.UTF16PtrFromString(value)
	return pointer
}

func fromWindow(hwnd uintptr) string {
	length, _, _ := procGetWindowTextLength.Call(hwnd)
	buffer := make([]uint16, length+1)
	copied, _, _ := procGetWindowText.Call(
		hwnd, uintptr(unsafe.Pointer(&buffer[0])), uintptr(len(buffer)),
	)
	return string(utf16.Decode(buffer[:copied]))
}

func setText(hwnd uintptr, value string) {
	procSetWindowText.Call(hwnd, uintptr(unsafe.Pointer(wide(value))))
}

func messageBox(text, title string, flags uintptr) uintptr {
	result, _, _ := procMessageBox.Call(
		mainWnd,
		uintptr(unsafe.Pointer(wide(text))),
		uintptr(unsafe.Pointer(wide(title))),
		flags,
	)
	return result
}

func createControl(class, title string, style uint32, x, y, w, h int32, parent, id uintptr) uintptr {
	hwnd, _, _ := procCreateWindowEx.Call(
		0,
		uintptr(unsafe.Pointer(wide(class))),
		uintptr(unsafe.Pointer(wide(title))),
		uintptr(style),
		uintptr(x), uintptr(y), uintptr(w), uintptr(h),
		parent, id, 0, 0,
	)
	font, _, _ := procGetStockObject.Call(defaultGuiFont)
	if hwnd != 0 {
		procSendMessage.Call(hwnd, wmSetFont, font, 1)
	}
	return hwnd
}

func label(text string, x, y, w, h int32) {
	createControl("STATIC", text, wsVisible|wsChild, x, y, w, h, mainWnd, 0)
}

func edit(text string, x, y, w, h int32, password bool) uintptr {
	style := uint32(wsChild | wsVisible | wsTabStop | wsBorder | esAutoHScroll)
	if password {
		style |= esPassword
	}
	return createControl("EDIT", text, style, x, y, w, h, mainWnd, 0)
}

func button(text string, x, y, w, h int32, id uintptr, defaultButton bool) uintptr {
	style := uint32(wsChild | wsVisible | wsTabStop)
	if defaultButton {
		style |= bsDefaultPush
	}
	return createControl("BUTTON", text, style, x, y, w, h, mainWnd, id)
}

func setStatus(value string) {
	uiMu.Lock()
	uiStatus = value
	uiMu.Unlock()
	procPostMessage.Call(mainWnd, wmSetStatus, 0, 0)
}

func renderStatus() {
	uiMu.Lock()
	value := uiStatus
	uiMu.Unlock()
	setText(logEdit, value)
}

func setBusy(value bool) {
	busy = value
	enabled := uintptr(1)
	if value {
		enabled = 0
	}
	procEnableWindow.Call(installBtn, enabled)
	procEnableWindow.Call(diagnoseBtn, enabled)
	procEnableWindow.Call(credentialsBtn, enabled)
	procEnableWindow.Call(uninstallBtn, enabled)
	if !hasExisting && !value {
		procEnableWindow.Call(credentialsBtn, 0)
		procEnableWindow.Call(uninstallBtn, 0)
	}
}

func installDir() string {
	root := os.Getenv("ProgramFiles")
	if root == "" {
		root = `C:\Program Files`
	}
	return filepath.Join(root, "FamilyTimeGuard")
}

func dataDir() string {
	root := os.Getenv("PROGRAMDATA")
	if root == "" {
		root = `C:\ProgramData`
	}
	return filepath.Join(root, "FamilyTimeGuard")
}

func configPath() string { return filepath.Join(dataDir(), "config.json") }

func loadConfig() (settings, error) {
	var config settings
	raw, err := os.ReadFile(configPath())
	if err != nil {
		return config, err
	}
	if err := json.Unmarshal(raw, &config); err != nil {
		return config, err
	}
	if config.AdminUser == "" {
		config.AdminUser = "admin"
	}
	if config.Port == 0 {
		config.Port = 8443
	}
	return config, nil
}

func createControls() {
	current, _ := loadConfig()
	child := current.ChildUser
	admin := current.AdminUser
	password := ""
	confirmation := ""
	if admin == "" {
		admin = "admin"
	}
	if !hasExisting {
		password = "admin"
		confirmation = "admin"
	}

	label("FAMILY TIME GUARD  |  Instalator i aktualizacja v"+version, 22, 14, 590, 25)
	label("Instalacja na komputerze dziecka. Historia i limity są zachowywane przy aktualizacji.", 22, 43, 590, 22)
	label("Konto systemowe dziecka:", 22, 78, 210, 20)
	childEdit = edit(child, 238, 74, 350, 27, false)
	label("Login panelu WWW:", 22, 116, 210, 20)
	loginEdit = edit(admin, 238, 112, 350, 27, false)
	label("Hasło panelu WWW:", 22, 154, 210, 20)
	passwordEdit = edit(password, 238, 150, 350, 27, true)
	label("Powtórz hasło:", 22, 192, 210, 20)
	confirmEdit = edit(confirmation, 238, 188, 350, 27, true)
	if hasExisting {
		label("Przy aktualizacji pozostaw oba pola hasła puste, aby zachować obecne hasło.", 22, 222, 590, 24)
	} else {
		label("Domyślnie: admin / admin. Program nie wymusza złożonego hasła.", 22, 222, 590, 24)
	}

	installBtn = button("Zainstaluj / Aktualizuj", 22, 258, 190, 36, idInstall, true)
	diagnoseBtn = button("Sprawdź działanie", 220, 258, 160, 36, idDiagnose, false)
	button("Otwórz panel", 388, 258, 120, 36, idOpen, false)
	button("Zamknij", 516, 258, 72, 36, idExit, false)
	credentialsBtn = button("Zapisz login / hasło", 22, 306, 190, 35, idCredentials, false)
	uninstallBtn = button("Odinstaluj", 220, 306, 160, 35, idUninstall, false)
	label("Zmiana danych logowania nie usuwa historii ani limitów.", 389, 303, 200, 46)
	if !hasExisting {
		procEnableWindow.Call(credentialsBtn, 0)
		procEnableWindow.Call(uninstallBtn, 0)
	}
	label("Stan instalacji i diagnostyka:", 22, 365, 560, 20)
	logEdit = createControl(
		"EDIT", "",
		wsChild|wsVisible|wsBorder|wsVScroll|esMultiline|esAutoVScroll|esReadOnly,
		22, 390, 566, 210, mainWnd, 0,
	)
	if hasExisting {
		setStatus("Wykryto wcześniejszą instalację. Kliknij 'Zainstaluj / Aktualizuj'.\r\nKonfiguracja, historia i dotychczasowe hasło zostaną zachowane, jeśli pola hasła pozostaną puste.")
	} else {
		setStatus("Gotowe do instalacji. Instalator pobierze prywatny runtime Python z python.org tylko przy pierwszej instalacji.\r\nPo instalacji program uruchamia się jako usługa Windows i automatycznie restartuje agenta po awarii.")
	}
}

func validSimpleText(value string, max int) bool {
	value = strings.TrimSpace(value)
	if value == "" || len([]rune(value)) > max {
		return false
	}
	return !strings.ContainsAny(value, "\r\n\x00")
}

func readFields(requirePassword bool) (child, admin, password string, ok bool) {
	child = strings.TrimSpace(fromWindow(childEdit))
	admin = strings.TrimSpace(fromWindow(loginEdit))
	password = fromWindow(passwordEdit)
	confirmation := fromWindow(confirmEdit)
	setText(passwordEdit, "")
	setText(confirmEdit, "")
	if !validSimpleText(child, 100) {
		messageBox("Podaj prawidłową nazwę konta systemowego dziecka.", "Brak konta", mbIconWarning)
		return "", "", "", false
	}
	if !validSimpleText(admin, 64) {
		messageBox("Podaj prawidłowy login panelu WWW.", "Brak loginu", mbIconWarning)
		return "", "", "", false
	}
	if requirePassword && password == "" {
		messageBox("Podaj hasło panelu WWW.", "Brak hasła", mbIconWarning)
		return "", "", "", false
	}
	if password != confirmation {
		messageBox("Oba pola hasła muszą być identyczne.", "Hasło", mbIconWarning)
		return "", "", "", false
	}
	if len([]rune(password)) > 256 {
		messageBox("Hasło może mieć maksymalnie 256 znaków.", "Hasło", mbIconWarning)
		return "", "", "", false
	}
	return child, admin, password, true
}

func wndProc(hwnd uintptr, msg uint32, wparam, lparam uintptr) uintptr {
	switch msg {
	case wmCreate:
		mainWnd = hwnd
		createControls()
		return 0
	case wmCommand:
		switch uint16(wparam & 0xffff) {
		case idInstall:
			if !busy {
				child, admin, password, ok := readFields(!hasExisting)
				if !ok {
					return 0
				}
				setBusy(true)
				go func() {
					err := installOrUpdate(child, admin, password)
					if err != nil {
						setStatus("Instalacja lub aktualizacja nie powiodła się:\r\n" + err.Error() + "\r\n\r\n" + diagnose())
						procPostMessage.Call(mainWnd, wmSetStatus, 0, 1)
					} else {
						hasExisting = true
						setStatus("Family Time Guard " + version + " został zainstalowany i panel odpowiada.\r\n" + lanURLs() + "\r\n\r\nPrzy aktualizacji zachowano historię, limit i konfigurację.")
						procPostMessage.Call(mainWnd, wmSetStatus, 0, 2)
					}
				}()
			}
		case idDiagnose:
			if !busy {
				setBusy(true)
				go func() {
					setStatus(diagnose())
					procPostMessage.Call(mainWnd, wmSetStatus, 0, 1)
				}()
			}
		case idCredentials:
			if !busy && hasExisting {
				child, admin, password, ok := readFields(false)
				if !ok {
					return 0
				}
				setBusy(true)
				go func() {
					if err := updateCredentials(child, admin, password); err != nil {
						setStatus("Nie udało się zapisać danych logowania:\r\n" + err.Error() + "\r\n\r\n" + diagnose())
					} else {
						setStatus("Zapisano login i hasło. Usługa została uruchomiona ponownie.\r\n" + lanURLs())
					}
					procPostMessage.Call(mainWnd, wmSetStatus, 0, 1)
				}()
			}
		case idUninstall:
			if !busy && hasExisting {
				runUninstall()
				procDestroyWindow.Call(mainWnd)
			}
		case idOpen:
			openURL("https://127.0.0.1:8443/login")
		case idExit:
			if !busy {
				procDestroyWindow.Call(mainWnd)
			}
		}
		return 0
	case wmSetStatus:
		renderStatus()
		if lparam != 0 {
			if lparam == 2 {
				hasExisting = true
			}
			setBusy(false)
		}
		return 0
	case wmClose:
		if !busy {
			procDestroyWindow.Call(hwnd)
		}
		return 0
	case wmDestroy:
		procPostQuitMessage.Call(0)
		return 0
	}
	result, _, _ := procDefWindowProc.Call(hwnd, uintptr(msg), wparam, lparam)
	return result
}

func isAdmin() bool {
	result, _, _ := procIsUserAnAdmin.Call()
	return result != 0
}

func elevate(arguments string) bool {
	exe, err := os.Executable()
	if err != nil {
		return false
	}
	result, _, _ := procShellExecute.Call(
		0,
		uintptr(unsafe.Pointer(wide("runas"))),
		uintptr(unsafe.Pointer(wide(exe))),
		uintptr(unsafe.Pointer(wide(arguments))),
		0,
		swShow,
	)
	return result > 32
}

func openURL(value string) {
	procShellExecute.Call(
		0,
		uintptr(unsafe.Pointer(wide("open"))),
		uintptr(unsafe.Pointer(wide(value))),
		0, 0, swShow,
	)
}

func runHidden(executable string, arguments ...string) ([]byte, error) {
	command := exec.Command(executable, arguments...)
	command.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
	return command.CombinedOutput()
}

func pbkdf2SHA256(password, salt []byte, iterations, keyLength int) []byte {
	blocks := (keyLength + sha256.Size - 1) / sha256.Size
	derived := make([]byte, 0, blocks*sha256.Size)
	for blockIndex := 1; blockIndex <= blocks; blockIndex++ {
		initial := append([]byte{}, salt...)
		initial = append(initial, byte(blockIndex>>24), byte(blockIndex>>16), byte(blockIndex>>8), byte(blockIndex))
		mac := hmac.New(sha256.New, password)
		_, _ = mac.Write(initial)
		u := mac.Sum(nil)
		t := append([]byte(nil), u...)
		for iteration := 1; iteration < iterations; iteration++ {
			mac = hmac.New(sha256.New, password)
			_, _ = mac.Write(u)
			u = mac.Sum(nil)
			for index := range t {
				t[index] ^= u[index]
			}
		}
		derived = append(derived, t...)
	}
	return derived[:keyLength]
}

func newPasswordHash(password string) (passwordHash, error) {
	if password == "" || len([]rune(password)) > 256 {
		return passwordHash{}, errors.New("hasło nie może być puste i może mieć maksymalnie 256 znaków")
	}
	salt := make([]byte, 16)
	if _, err := rand.Read(salt); err != nil {
		return passwordHash{}, err
	}
	hash := pbkdf2SHA256([]byte(password), salt, 400000, 32)
	return passwordHash{
		SaltB64:    base64.StdEncoding.EncodeToString(salt),
		HashB64:    base64.StdEncoding.EncodeToString(hash),
		Iterations: 400000,
	}, nil
}

func unzipBytes(source []byte, destination string) error {
	reader, err := zip.NewReader(bytes.NewReader(source), int64(len(source)))
	if err != nil {
		return err
	}
	return unzipReader(reader.File, destination)
}

func unzipFile(path, destination string) error {
	reader, err := zip.OpenReader(path)
	if err != nil {
		return err
	}
	defer reader.Close()
	return unzipReader(reader.File, destination)
}

func unzipReader(files []*zip.File, destination string) error {
	for _, file := range files {
		clean := filepath.Clean(filepath.FromSlash(file.Name))
		if clean == "." || strings.HasPrefix(clean, "..") || filepath.IsAbs(clean) {
			return errors.New("nieprawidłowa ścieżka w archiwum")
		}
		target := filepath.Join(destination, clean)
		if file.FileInfo().IsDir() {
			if err := os.MkdirAll(target, 0755); err != nil {
				return err
			}
			continue
		}
		if err := os.MkdirAll(filepath.Dir(target), 0755); err != nil {
			return err
		}
		input, err := file.Open()
		if err != nil {
			return err
		}
		output, err := os.OpenFile(target, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0644)
		if err != nil {
			input.Close()
			return err
		}
		_, copyErr := io.Copy(output, input)
		closeErr := output.Close()
		input.Close()
		if copyErr != nil {
			return copyErr
		}
		if closeErr != nil {
			return closeErr
		}
	}
	return nil
}

func copyFile(source, target string) error {
	input, err := os.Open(source)
	if err != nil {
		return err
	}
	defer input.Close()
	if err := os.MkdirAll(filepath.Dir(target), 0755); err != nil {
		return err
	}
	output, err := os.OpenFile(target, os.O_CREATE|os.O_TRUNC|os.O_WRONLY, 0755)
	if err != nil {
		return err
	}
	_, copyErr := io.Copy(output, input)
	closeErr := output.Close()
	if copyErr != nil {
		return copyErr
	}
	return closeErr
}

func copyTree(source, target string) error {
	return filepath.Walk(source, func(path string, info os.FileInfo, err error) error {
		if err != nil {
			return err
		}
		relative, err := filepath.Rel(source, path)
		if err != nil {
			return err
		}
		destination := filepath.Join(target, relative)
		if info.IsDir() {
			return os.MkdirAll(destination, 0755)
		}
		return copyFile(path, destination)
	})
}

func downloadPythonRuntime(runtimeDir string) error {
	pythonw := filepath.Join(runtimeDir, "pythonw.exe")
	if _, err := os.Stat(pythonw); err == nil {
		return nil
	}
	setStatus("Pobieranie prywatnego runtime Python 3.13.16 z python.org...\r\nTo jest wykonywane tylko przy pierwszej instalacji.")
	client := &http.Client{Timeout: 4 * time.Minute}
	response, err := client.Get(pythonURL)
	if err != nil {
		return fmt.Errorf("nie można pobrać runtime Python: %w", err)
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return fmt.Errorf("python.org zwrócił HTTP %d", response.StatusCode)
	}
	temp, err := os.CreateTemp("", "ftg-python-*.zip")
	if err != nil {
		return err
	}
	tempPath := temp.Name()
	defer os.Remove(tempPath)
	hasher := sha256.New()
	written, err := io.Copy(io.MultiWriter(temp, hasher), io.LimitReader(response.Body, 40*1024*1024))
	closeErr := temp.Close()
	if err != nil {
		return err
	}
	if closeErr != nil {
		return closeErr
	}
	if written < 5*1024*1024 {
		return errors.New("pobrany runtime Python jest zbyt mały")
	}
	checksum := hex.EncodeToString(hasher.Sum(nil))
	if !strings.EqualFold(checksum, pythonSHA256) {
		return fmt.Errorf("suma SHA-256 runtime Python nie zgadza się: %s", checksum)
	}
	_ = os.RemoveAll(runtimeDir)
	if err := os.MkdirAll(runtimeDir, 0755); err != nil {
		return err
	}
	if err := unzipFile(tempPath, runtimeDir); err != nil {
		return fmt.Errorf("rozpakowanie runtime Python: %w", err)
	}
	pth := filepath.Join(runtimeDir, "python313._pth")
	content := "python313.zip\r\n.\r\n..\\app\r\n"
	if err := os.WriteFile(pth, []byte(content), 0644); err != nil {
		return err
	}
	if _, err := os.Stat(pythonw); err != nil {
		return errors.New("po rozpakowaniu brakuje pythonw.exe")
	}
	return nil
}

func generateTLSIfMissing() error {
	certPath := filepath.Join(dataDir(), "https-cert.pem")
	keyPath := filepath.Join(dataDir(), "https-key.pem")
	if _, certErr := os.Stat(certPath); certErr == nil {
		if _, keyErr := os.Stat(keyPath); keyErr == nil {
			return nil
		}
	}
	key, err := ecdsa.GenerateKey(elliptic.P256(), rand.Reader)
	if err != nil {
		return err
	}
	serialLimit := new(big.Int).Lsh(big.NewInt(1), 128)
	serial, err := rand.Int(rand.Reader, serialLimit)
	if err != nil {
		return err
	}
	hostname, _ := os.Hostname()
	template := x509.Certificate{
		SerialNumber:          serial,
		Subject:               pkix.Name{CommonName: "Family Time Guard local"},
		NotBefore:             time.Now().Add(-24 * time.Hour),
		NotAfter:              time.Now().AddDate(5, 0, 0),
		KeyUsage:              x509.KeyUsageDigitalSignature | x509.KeyUsageKeyEncipherment,
		ExtKeyUsage:           []x509.ExtKeyUsage{x509.ExtKeyUsageServerAuth},
		BasicConstraintsValid: true,
		DNSNames:              []string{"localhost"},
		IPAddresses:           []net.IP{net.ParseIP("127.0.0.1")},
	}
	if hostname != "" {
		template.DNSNames = append(template.DNSNames, hostname)
	}
	interfaces, _ := net.Interfaces()
	for _, iface := range interfaces {
		addresses, _ := iface.Addrs()
		for _, address := range addresses {
			var ip net.IP
			switch value := address.(type) {
			case *net.IPNet:
				ip = value.IP
			case *net.IPAddr:
				ip = value.IP
			}
			if ip4 := ip.To4(); ip4 != nil && !ip4.IsLoopback() && !ip4.IsUnspecified() {
				template.IPAddresses = append(template.IPAddresses, ip4)
			}
		}
	}
	der, err := x509.CreateCertificate(rand.Reader, &template, &template, &key.PublicKey, key)
	if err != nil {
		return err
	}
	keyDER, err := x509.MarshalPKCS8PrivateKey(key)
	if err != nil {
		return err
	}
	certPEM := pem.EncodeToMemory(&pem.Block{Type: "CERTIFICATE", Bytes: der})
	keyPEM := pem.EncodeToMemory(&pem.Block{Type: "PRIVATE KEY", Bytes: keyDER})
	if err := os.WriteFile(certPath, certPEM, 0600); err != nil {
		return err
	}
	return os.WriteFile(keyPath, keyPEM, 0600)
}

func secureDirectories() error {
	if err := os.MkdirAll(dataDir(), 0700); err != nil {
		return err
	}
	if err := os.MkdirAll(installDir(), 0755); err != nil {
		return err
	}
	commands := [][]string{
		{dataDir(), "/inheritance:r"},
		{dataDir(), "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F"},
		{installDir(), "/inheritance:r"},
		{installDir(), "/grant:r", "*S-1-5-18:(OI)(CI)F", "*S-1-5-32-544:(OI)(CI)F", "*S-1-5-32-545:(OI)(CI)RX"},
	}
	for _, arguments := range commands {
		if output, err := runHidden("icacls.exe", arguments...); err != nil {
			return fmt.Errorf("ustawianie uprawnień: %w: %s", err, string(output))
		}
	}
	return nil
}

func writeConfig(child, admin, password string) error {
	config, err := loadConfig()
	if err != nil && !os.IsNotExist(err) {
		return err
	}
	isNew := os.IsNotExist(err)
	if isNew {
		config.Port = 8443
	}
	config.ChildUser = child
	config.AdminUser = admin
	config.HostExe = filepath.Join(installDir(), "FamilyTimeGuardHost.exe")
	if config.Port == 0 {
		config.Port = 8443
	}
	if password != "" {
		config.AdminPassword, err = newPasswordHash(password)
		if err != nil {
			return err
		}
	}
	if config.AdminPassword.Iterations == 0 {
		return errors.New("brakuje hasła panelu WWW")
	}
	raw, err := json.MarshalIndent(config, "", "  ")
	if err != nil {
		return err
	}
	temp := configPath() + ".setup.tmp"
	if err := os.WriteFile(temp, raw, 0600); err != nil {
		return err
	}
	return os.Rename(temp, configPath())
}

func stopOldComponents() {
	_, _ = runHidden("sc.exe", "stop", "FamilyTimeGuard")
	time.Sleep(2 * time.Second)
	_, _ = runHidden("taskkill.exe", "/F", "/IM", "FamilyTimeGuardHost.exe")
	_, _ = runHidden("schtasks.exe", "/End", "/TN", "FamilyTimeGuardAgent")
	_, _ = runHidden("schtasks.exe", "/Delete", "/TN", "FamilyTimeGuardAgent", "/F")
	_, _ = runHidden("taskkill.exe", "/F", "/IM", "TimeGuardian.exe")
	_, _ = runHidden("reg.exe", "delete", `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`, "/v", "FamilyTimeGuardTray", "/f")
}

func testWindowsHost() error {
	host := filepath.Join(installDir(), "FamilyTimeGuardHost.exe")
	output, err := runHidden(host, "--self-test-service")
	if err != nil {
		return fmt.Errorf("test startowy hosta Windows nie powiódł się: %w: %s", err, strings.TrimSpace(string(output)))
	}
	return nil
}

func installService() error {
	host := filepath.Join(installDir(), "FamilyTimeGuardHost.exe")
	binaryPath := fmt.Sprintf("\"%s\" --service", host)
	_, queryErr := runHidden("sc.exe", "query", "FamilyTimeGuard")
	var output []byte
	var err error
	if queryErr == nil {
		output, err = runHidden(
			"sc.exe", "config", "FamilyTimeGuard",
			"binPath=", binaryPath,
			"type=", "own",
			"start=", "auto",
			"error=", "normal",
			"obj=", "LocalSystem",
			"DisplayName=", "Family Time Guard",
		)
	} else {
		output, err = runHidden(
			"sc.exe", "create", "FamilyTimeGuard",
			"binPath=", binaryPath,
			"type=", "own",
			"start=", "auto",
			"error=", "normal",
			"obj=", "LocalSystem",
			"DisplayName=", "Family Time Guard",
		)
	}
	if err != nil {
		return fmt.Errorf("rejestracja usługi: %w: %s", err, string(output))
	}
	_, _ = runHidden("sc.exe", "description", "FamilyTimeGuard", "Kontrola czasu dziecka i lokalny panel administratora")
	_, _ = runHidden("sc.exe", "failure", "FamilyTimeGuard", "reset=", "86400", "actions=", "restart/5000/restart/10000/restart/30000")
	_, _ = runHidden("sc.exe", "failureflag", "FamilyTimeGuard", "1")
	return nil
}

func installRunKey() error {
	host := filepath.Join(installDir(), "FamilyTimeGuardHost.exe")
	value := fmt.Sprintf("\"%s\" --timer", host)
	output, err := runHidden(
		"reg.exe", "add", `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`,
		"/v", "FamilyTimeGuardTimer", "/t", "REG_SZ", "/d", value, "/f",
	)
	if err != nil {
		return fmt.Errorf("autostart licznika: %w: %s", err, string(output))
	}
	return nil
}

func installFirewall() {
	_, _ = runHidden("netsh.exe", "advfirewall", "firewall", "delete", "rule", "name=Family Time Guard HTTPS (LAN)")
	_, _ = runHidden(
		"netsh.exe", "advfirewall", "firewall", "add", "rule",
		"name=Family Time Guard HTTPS (LAN)", "dir=in", "action=allow",
		"protocol=TCP", "localport=8443", "profile=private", "remoteip=localsubnet",
	)
}

func installManager() error {
	current, err := os.Executable()
	if err != nil {
		return err
	}
	target := filepath.Join(installDir(), "Manager.exe")
	if !strings.EqualFold(filepath.Clean(current), filepath.Clean(target)) {
		if err := copyFile(current, target); err != nil {
			return err
		}
	}
	key := `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\FamilyTimeGuard`
	values := [][2]string{
		{"DisplayName", "Family Time Guard"},
		{"DisplayVersion", version},
		{"Publisher", "Family Time Guard"},
		{"UninstallString", fmt.Sprintf("\"%s\" --uninstall", target)},
		{"ModifyPath", fmt.Sprintf("\"%s\"", target)},
		{"DisplayIcon", target},
		{"InstallLocation", installDir()},
		{"NoRepair", "0"},
	}
	for _, item := range values {
		valueType := "REG_SZ"
		if item[0] == "NoRepair" {
			valueType = "REG_DWORD"
		}
		output, err := runHidden("reg.exe", "add", key, "/v", item[0], "/t", valueType, "/d", item[1], "/f")
		if err != nil {
			return fmt.Errorf("rejestr deinstalatora: %w: %s", err, string(output))
		}
	}
	return nil
}

func serviceDiagnostics() string {
	query, _ := runHidden("sc.exe", "queryex", "FamilyTimeGuard")
	config, _ := runHidden("sc.exe", "qc", "FamilyTimeGuard")
	serviceLog := readLast(filepath.Join(dataDir(), "service.log"), 5000)
	agentLog := readLast(filepath.Join(dataDir(), "agent.log"), 2500)
	return strings.TrimSpace(
		"Stan usługi:\r\n" + string(query) +
			"\r\nKonfiguracja usługi:\r\n" + string(config) +
			"\r\nservice.log:\r\n" + serviceLog +
			"\r\nagent.log:\r\n" + agentLog,
	)
}

func installOrUpdate(child, admin, password string) error {
	setStatus("Przygotowanie aktualizacji i zatrzymywanie wcześniejszej wersji...")
	stopOldComponents()
	if err := secureDirectories(); err != nil {
		return err
	}

	temp, err := os.MkdirTemp("", "FTG-setup-*")
	if err != nil {
		return err
	}
	defer os.RemoveAll(temp)
	if err := unzipBytes(payload, temp); err != nil {
		return err
	}
	sourceRoot := filepath.Join(temp, "FamilyTimeGuard")
	appTarget := filepath.Join(installDir(), "app")
	_ = os.RemoveAll(appTarget)
	if err := copyTree(filepath.Join(sourceRoot, "app"), appTarget); err != nil {
		return fmt.Errorf("kopiowanie agenta: %w", err)
	}
	if err := copyFile(filepath.Join(sourceRoot, "FamilyTimeGuardHost.exe"), filepath.Join(installDir(), "FamilyTimeGuardHost.exe")); err != nil {
		return fmt.Errorf("kopiowanie hosta Windows: %w", err)
	}

	setStatus("Sprawdzanie hosta usługi Windows...")
	if err := testWindowsHost(); err != nil {
		return err
	}

	if err := downloadPythonRuntime(filepath.Join(installDir(), "runtime")); err != nil {
		return err
	}
	if err := writeConfig(child, admin, password); err != nil {
		return err
	}
	if err := generateTLSIfMissing(); err != nil {
		return fmt.Errorf("tworzenie certyfikatu HTTPS: %w", err)
	}
	if err := secureDirectories(); err != nil {
		return err
	}
	if err := installService(); err != nil {
		return err
	}
	if err := installRunKey(); err != nil {
		return err
	}
	installFirewall()
	if err := installManager(); err != nil {
		return err
	}
	setStatus("Uruchamianie usługi i sprawdzanie lokalnego panelu HTTPS...")
	startOutput, startErr := runHidden("sc.exe", "start", "FamilyTimeGuard")
	var lastErr error
	for attempt := 0; attempt < 45; attempt++ {
		if err := testLocalHTTPS(); err == nil {
			return nil
		} else {
			lastErr = err
		}
		time.Sleep(time.Second)
	}
	details := serviceDiagnostics()
	if startErr != nil {
		return fmt.Errorf(
			"usługa nie wystartowała (%v: %s); panel nie odpowiedział: %v\r\n\r\n%s",
			startErr,
			strings.TrimSpace(string(startOutput)),
			lastErr,
			details,
		)
	}
	return fmt.Errorf("usługa została uruchomiona, ale panel nie odpowiedział: %v\r\n\r\n%s", lastErr, details)
}

func updateCredentials(child, admin, password string) error {
	if err := writeConfig(child, admin, password); err != nil {
		return err
	}
	_, _ = runHidden("sc.exe", "stop", "FamilyTimeGuard")
	time.Sleep(2 * time.Second)
	_, _ = runHidden("sc.exe", "start", "FamilyTimeGuard")
	var lastErr error
	for attempt := 0; attempt < 20; attempt++ {
		if err := testLocalHTTPS(); err == nil {
			return nil
		} else {
			lastErr = err
		}
		time.Sleep(time.Second)
	}
	return fmt.Errorf("dane zapisano, ale panel nie wrócił po restarcie: %v", lastErr)
}

func testLocalHTTPS() error {
	transport := &http.Transport{
		TLSClientConfig:   &tlsConfigInsecureLoopback,
		DisableKeepAlives: true,
	}
	client := &http.Client{Timeout: 3 * time.Second, Transport: transport}
	response, err := client.Get("https://127.0.0.1:8443/health")
	if err != nil {
		return err
	}
	body, _ := io.ReadAll(io.LimitReader(response.Body, 4096))
	response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return fmt.Errorf("HTTP %d: %s", response.StatusCode, strings.TrimSpace(string(body)))
	}
	return nil
}

var tlsConfigInsecureLoopback = tls.Config{InsecureSkipVerify: true}

func readLast(path string, maximum int) string {
	data, err := os.ReadFile(path)
	if err != nil {
		return "Brak pliku: " + path
	}
	if len(data) > maximum {
		data = data[len(data)-maximum:]
	}
	return string(data)
}

func lanURLs() string {
	result := []string{"Na komputerze dziecka: https://127.0.0.1:8443/login"}
	interfaces, err := net.Interfaces()
	if err != nil {
		return strings.Join(result, "\r\n")
	}
	seen := map[string]bool{}
	for _, iface := range interfaces {
		if iface.Flags&net.FlagLoopback != 0 || iface.Flags&net.FlagUp == 0 {
			continue
		}
		addresses, _ := iface.Addrs()
		for _, address := range addresses {
			var ip net.IP
			switch value := address.(type) {
			case *net.IPNet:
				ip = value.IP
			case *net.IPAddr:
				ip = value.IP
			}
			if ip4 := ip.To4(); ip4 != nil && ip4.IsPrivate() {
				text := ip4.String()
				if !seen[text] {
					seen[text] = true
					result = append(result, "Telefon / PC w LAN: https://"+text+":8443/login")
				}
			}
		}
	}
	return strings.Join(result, "\r\n")
}

func diagnose() string {
	var builder strings.Builder
	builder.WriteString("Family Time Guard " + version + " - diagnostyka\r\n")
	builder.WriteString(time.Now().Format("2006-01-02 15:04:05") + "\r\n")
	builder.WriteString(lanURLs() + "\r\n\r\n")
	service, _ := runHidden("sc.exe", "queryex", "FamilyTimeGuard")
	serviceConfig, _ := runHidden("sc.exe", "qc", "FamilyTimeGuard")
	builder.WriteString("Usługa Windows:\r\n" + string(service) + "\r\n")
	builder.WriteString("Konfiguracja usługi:\r\n" + string(serviceConfig) + "\r\n")
	if err := testWindowsHost(); err != nil {
		builder.WriteString("Test hosta Windows: BŁĄD: " + err.Error() + "\r\n")
	} else {
		builder.WriteString("Test hosta Windows: OK\r\n")
	}
	if err := testLocalHTTPS(); err != nil {
		builder.WriteString("Panel HTTPS / health: BŁĄD: " + err.Error() + "\r\n")
	} else {
		builder.WriteString("Panel HTTPS / health: OK\r\n")
	}
	builder.WriteString("\r\nOstatnie wpisy service.log:\r\n" + readLast(filepath.Join(dataDir(), "service.log"), 2200))
	builder.WriteString("\r\n\r\nOstatnie wpisy agent.log:\r\n" + readLast(filepath.Join(dataDir(), "agent.log"), 3200))
	builder.WriteString("\r\n\r\nProfil sieci Windows powinien być ustawiony jako Prywatny.")
	return builder.String()
}

func runUninstall() {
	current, err := os.Executable()
	if err != nil {
		messageBox(err.Error(), "Family Time Guard", mbIconWarning)
		return
	}
	fromTemp := len(os.Args) > 1 && os.Args[1] == "--uninstall-temp"
	if !isAdmin() {
		_ = elevate("--uninstall")
		return
	}
	if !fromTemp {
		tempDir, err := os.MkdirTemp("", "FTG-remove-*")
		if err != nil {
			messageBox(err.Error(), "Family Time Guard", mbIconWarning)
			return
		}
		tempExe := filepath.Join(tempDir, "RemoveFamilyTimeGuard.exe")
		if err := copyFile(current, tempExe); err != nil {
			messageBox(err.Error(), "Family Time Guard", mbIconWarning)
			return
		}
		command := exec.Command(tempExe, "--uninstall-temp")
		command.SysProcAttr = &syscall.SysProcAttr{HideWindow: true}
		if err := command.Start(); err != nil {
			messageBox(err.Error(), "Family Time Guard", mbIconWarning)
		}
		return
	}

	answer := messageBox("Usunąć Family Time Guard z tego komputera?", "Odinstalowanie", mbYesNo|mbIconWarning)
	if answer != idYes {
		return
	}
	deleteData := messageBox("Usunąć także historię, limit i konfigurację?\r\nWybierz Nie, aby zachować dane do przyszłej instalacji.", "Dane programu", mbYesNo|mbIconWarning) == idYes

	_, _ = runHidden("sc.exe", "stop", "FamilyTimeGuard")
	time.Sleep(2 * time.Second)
	_, _ = runHidden("sc.exe", "delete", "FamilyTimeGuard")
	_, _ = runHidden("taskkill.exe", "/F", "/IM", "FamilyTimeGuardHost.exe")
	_, _ = runHidden("schtasks.exe", "/Delete", "/TN", "FamilyTimeGuardAgent", "/F")
	_, _ = runHidden("reg.exe", "delete", `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`, "/v", "FamilyTimeGuardTimer", "/f")
	_, _ = runHidden("reg.exe", "delete", `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run`, "/v", "FamilyTimeGuardTray", "/f")
	_, _ = runHidden("netsh.exe", "advfirewall", "firewall", "delete", "rule", "name=Family Time Guard HTTPS (LAN)")
	_, _ = runHidden("reg.exe", "delete", `HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\FamilyTimeGuard`, "/f")
	_ = os.RemoveAll(installDir())
	if deleteData {
		_ = os.RemoveAll(dataDir())
	}
	text := "Program został usunięty. Historia i konfiguracja pozostały na komputerze."
	if deleteData {
		text = "Program oraz jego historia i konfiguracja zostały usunięte."
	}
	messageBox(text, "Family Time Guard", mbIconInfo)
}

func main() {
	runtime.LockOSThread()
	if len(os.Args) > 1 && (os.Args[1] == "--uninstall" || os.Args[1] == "--uninstall-temp") {
		runUninstall()
		return
	}
	if !isAdmin() {
		if !elevate("--elevated") {
			messageBox("Do instalacji wymagane są uprawnienia administratora.", "Family Time Guard", mbIconWarning)
		}
		return
	}
	if _, err := loadConfig(); err == nil {
		hasExisting = true
	}
	instance, _, _ := procGetModuleHandle.Call(0)
	className := wide("FTGInstallerNative13")
	wndProcCB = syscall.NewCallback(wndProc)
	cursor, _, _ := procLoadCursor.Call(0, 32512)
	wc := wndClassEx{
		Size: uint32(unsafe.Sizeof(wndClassEx{})), WndProc: wndProcCB,
		Instance: instance, Cursor: cursor, Background: colorWindow + 1,
		ClassName: className,
	}
	registered, _, _ := procRegisterClassEx.Call(uintptr(unsafe.Pointer(&wc)))
	if registered == 0 {
		messageBox("Nie udało się uruchomić okna instalatora.", "Family Time Guard", mbIconWarning)
		return
	}
	mainWnd, _, _ = procCreateWindowEx.Call(
		0,
		uintptr(unsafe.Pointer(className)),
		uintptr(unsafe.Pointer(wide("Family Time Guard - Instalator / Aktualizacja"))),
		wsOverlappedWindow|wsVisible,
		220, 100, 635, 665,
		0, 0, instance, 0,
	)
	if mainWnd == 0 {
		messageBox("Nie udało się utworzyć okna instalatora.", "Family Time Guard", mbIconWarning)
		return
	}
	procShowWindow.Call(mainWnd, swShow)
	procUpdateWindow.Call(mainWnd)
	var msg message
	for {
		value, _, _ := procGetMessage.Call(uintptr(unsafe.Pointer(&msg)), 0, 0, 0)
		if int32(value) <= 0 {
			break
		}
		procTranslateMessage.Call(uintptr(unsafe.Pointer(&msg)))
		procDispatchMessage.Call(uintptr(unsafe.Pointer(&msg)))
	}
}
