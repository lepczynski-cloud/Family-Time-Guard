//go:build windows

package main

import (
	"crypto/tls"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"log"
	"net/http"
	"net/url"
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

const (
	appVersion  = "1.3.1"
	serviceName = "FamilyTimeGuard"

	serviceWin32OwnProcess = 0x00000010
	serviceStartPending    = 0x00000002
	serviceStopPending     = 0x00000003
	serviceRunning         = 0x00000004
	serviceStopped         = 0x00000001
	serviceAcceptStop      = 0x00000001
	serviceAcceptShutdown  = 0x00000004
	serviceControlStop     = 0x00000001
	serviceControlShutdown = 0x00000005

	wsVisible     = 0x10000000
	wsChild       = 0x40000000
	wsTabStop     = 0x00010000
	wsCaption     = 0x00C00000
	wsSysMenu     = 0x00080000
	wsMinimizeBox = 0x00020000
	bsPushButton  = 0x00000000

	wmCreate   = 0x0001
	wmDestroy  = 0x0002
	wmClose    = 0x0010
	wmCommand  = 0x0111
	wmTimer    = 0x0113
	wmSetFont  = 0x0030
	wmAppState = 0x8001

	swShow     = 5
	swMinimize = 6

	colorWindow    = 5
	defaultGuiFont = 17
	idMinimize     = 1001

	mbOK              = 0x00000000
	mbIconWarning     = 0x00000030
	mbTopmost         = 0x00040000
	errorAlreadyExist = 183

	jobObjectExtendedLimitInformation = 9
	jobObjectLimitKillOnJobClose      = 0x00002000
	processSetQuota                   = 0x0100
	processTerminate                  = 0x0001
)

var (
	kernel32 = syscall.NewLazyDLL("kernel32.dll")
	user32   = syscall.NewLazyDLL("user32.dll")
	advapi32 = syscall.NewLazyDLL("advapi32.dll")
	gdi32    = syscall.NewLazyDLL("gdi32.dll")

	procStartServiceCtrlDispatcher = advapi32.NewProc("StartServiceCtrlDispatcherW")
	procRegisterServiceHandlerEx   = advapi32.NewProc("RegisterServiceCtrlHandlerExW")
	procSetServiceStatus           = advapi32.NewProc("SetServiceStatus")

	procRegisterClassEx  = user32.NewProc("RegisterClassExW")
	procCreateWindowEx   = user32.NewProc("CreateWindowExW")
	procDefWindowProc    = user32.NewProc("DefWindowProcW")
	procGetMessage       = user32.NewProc("GetMessageW")
	procTranslateMessage = user32.NewProc("TranslateMessage")
	procDispatchMessage  = user32.NewProc("DispatchMessageW")
	procPostQuitMessage  = user32.NewProc("PostQuitMessage")
	procDestroyWindow    = user32.NewProc("DestroyWindow")
	procShowWindow       = user32.NewProc("ShowWindow")
	procUpdateWindow     = user32.NewProc("UpdateWindow")
	procPostMessage      = user32.NewProc("PostMessageW")
	procSendMessage      = user32.NewProc("SendMessageW")
	procSetWindowText    = user32.NewProc("SetWindowTextW")
	procMessageBox       = user32.NewProc("MessageBoxW")
	procLoadCursor       = user32.NewProc("LoadCursorW")
	procSetTimer         = user32.NewProc("SetTimer")
	procKillTimer        = user32.NewProc("KillTimer")
	procLockWorkStation  = user32.NewProc("LockWorkStation")

	procGetModuleHandle         = kernel32.NewProc("GetModuleHandleW")
	procGetStockObject          = gdi32.NewProc("GetStockObject")
	procCreateMutex             = kernel32.NewProc("CreateMutexW")
	procGetLastError            = kernel32.NewProc("GetLastError")
	procCloseHandle             = kernel32.NewProc("CloseHandle")
	procCreateJobObject         = kernel32.NewProc("CreateJobObjectW")
	procSetInformationJobObject = kernel32.NewProc("SetInformationJobObject")
	procAssignProcessToJob      = kernel32.NewProc("AssignProcessToJobObject")
	procOpenProcess             = kernel32.NewProc("OpenProcess")
	procGetUserName             = advapi32.NewProc("GetUserNameW")
)

type serviceTableEntry struct {
	serviceName *uint16
	serviceProc uintptr
}

type serviceStatus struct {
	ServiceType             uint32
	CurrentState            uint32
	ControlsAccepted        uint32
	Win32ExitCode           uint32
	ServiceSpecificExitCode uint32
	CheckPoint              uint32
	WaitHint                uint32
}

type jobObjectBasicLimitInformation struct {
	PerProcessUserTimeLimit int64
	PerJobUserTimeLimit     int64
	LimitFlags              uint32
	MinimumWorkingSetSize   uintptr
	MaximumWorkingSetSize   uintptr
	ActiveProcessLimit      uint32
	Affinity                uintptr
	PriorityClass           uint32
	SchedulingClass         uint32
}

type ioCounters struct {
	ReadOperationCount  uint64
	WriteOperationCount uint64
	OtherOperationCount uint64
	ReadTransferCount   uint64
	WriteTransferCount  uint64
	OtherTransferCount  uint64
}

type jobObjectExtendedLimitInformationStruct struct {
	BasicLimitInformation jobObjectBasicLimitInformation
	IoInfo                ioCounters
	ProcessMemoryLimit    uintptr
	JobMemoryLimit        uintptr
	PeakProcessMemoryUsed uintptr
	PeakJobMemoryUsed     uintptr
}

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

type timerStatus struct {
	Day              string `json:"day"`
	ChildUser        string `json:"child_user"`
	RemainingSeconds int    `json:"remaining_seconds"`
	UsageSeconds     int    `json:"usage_seconds"`
	LockedByPolicy   bool   `json:"locked_by_policy"`
	SessionLabel     string `json:"session_label"`
}

var (
	serviceStopOnce sync.Once
	serviceStopCh   = make(chan struct{})
	serviceHandle   uintptr

	mainWnd       uintptr
	counterLabel  uintptr
	statusLabel   uintptr
	timerStateMu  sync.Mutex
	timerState    *timerStatus
	timerSeenAt   time.Time
	timerUIAt     time.Time
	timerCurrent  string
	timerWarnings = map[string]bool{}
	windowProcCB  uintptr
)

func wide(s string) *uint16 {
	ptr, _ := syscall.UTF16PtrFromString(s)
	return ptr
}

func setText(hwnd uintptr, value string) {
	procSetWindowText.Call(hwnd, uintptr(unsafe.Pointer(wide(value))))
}

func dataDir() string {
	root := os.Getenv("PROGRAMDATA")
	if root == "" {
		root = `C:\ProgramData`
	}
	return filepath.Join(root, "FamilyTimeGuard")
}

func executableDir() string {
	exe, err := os.Executable()
	if err != nil {
		return `C:\Program Files\FamilyTimeGuard`
	}
	return filepath.Dir(exe)
}

func configureServiceLog() {
	_ = os.MkdirAll(dataDir(), 0755)
	path := filepath.Join(dataDir(), "service.log")
	file, err := os.OpenFile(path, os.O_CREATE|os.O_APPEND|os.O_WRONLY, 0600)
	if err == nil {
		log.SetOutput(file)
	}
	log.SetFlags(log.Ldate | log.Ltime | log.Lmicroseconds)
}

func reportServiceStatus(state, accepted, exitCode, checkpoint, waitHint uint32) {
	if serviceHandle == 0 {
		return
	}
	status := serviceStatus{
		ServiceType:      serviceWin32OwnProcess,
		CurrentState:     state,
		ControlsAccepted: accepted,
		Win32ExitCode:    exitCode,
		CheckPoint:       checkpoint,
		WaitHint:         waitHint,
	}
	procSetServiceStatus.Call(serviceHandle, uintptr(unsafe.Pointer(&status)))
}

type serviceMainCallback func(uintptr, uintptr) uintptr
type serviceHandlerCallback func(uintptr, uintptr, uintptr, uintptr) uintptr

// Compile-time checks are intentional. syscall.NewCallback requires exactly one
// uintptr-sized result. A previous void serviceMain callback compiled on Linux
// but panicked immediately when the Windows service process started.
var _ serviceMainCallback = serviceMain
var _ serviceHandlerCallback = serviceHandler

func serviceHandler(control, eventType, eventData, context uintptr) uintptr {
	switch uint32(control) {
	case serviceControlStop, serviceControlShutdown:
		reportServiceStatus(serviceStopPending, 0, 0, 1, 15000)
		serviceStopOnce.Do(func() { close(serviceStopCh) })
	}
	return 0
}

func serviceMain(argc, argv uintptr) uintptr {
	configureServiceLog()
	handlerCB := syscall.NewCallback(serviceHandler)
	handle, _, handlerErr := procRegisterServiceHandlerEx.Call(
		uintptr(unsafe.Pointer(wide(serviceName))), handlerCB, 0,
	)
	serviceHandle = handle
	if serviceHandle == 0 {
		log.Printf("RegisterServiceCtrlHandlerExW failed: %v", handlerErr)
		return 0
	}
	reportServiceStatus(serviceStartPending, 0, 0, 1, 10000)
	log.Printf("service %s starting, host version %s", serviceName, appVersion)
	reportServiceStatus(serviceRunning, serviceAcceptStop|serviceAcceptShutdown, 0, 0, 0)
	superviseAgent(serviceStopCh)
	reportServiceStatus(serviceStopped, 0, 0, 0, 0)
	return 0
}

func runAsService() (err error) {
	defer func() {
		if recovered := recover(); recovered != nil {
			err = fmt.Errorf("service callback initialization failed: %v", recovered)
		}
	}()
	serviceCB := syscall.NewCallback(serviceMain)
	name := wide(serviceName)
	table := []serviceTableEntry{
		{serviceName: name, serviceProc: serviceCB},
		{serviceName: nil, serviceProc: 0},
	}
	ret, _, callErr := procStartServiceCtrlDispatcher.Call(uintptr(unsafe.Pointer(&table[0])))
	if ret == 0 {
		return callErr
	}
	return nil
}

func serviceCallbackSelfTest() (err error) {
	defer func() {
		if recovered := recover(); recovered != nil {
			err = fmt.Errorf("Windows callback self-test failed: %v", recovered)
		}
	}()
	if syscall.NewCallback(serviceMain) == 0 {
		return errors.New("service main callback pointer is zero")
	}
	if syscall.NewCallback(serviceHandler) == 0 {
		return errors.New("service handler callback pointer is zero")
	}
	return nil
}

func healthClient() *http.Client {
	transport := &http.Transport{
		TLSClientConfig:   &tls.Config{InsecureSkipVerify: true}, // loopback-only health probe
		DisableKeepAlives: true,
	}
	return &http.Client{Timeout: 3 * time.Second, Transport: transport}
}

func healthOK(client *http.Client) bool {
	response, err := client.Get("https://127.0.0.1:8443/health")
	if err != nil {
		return false
	}
	_, _ = io.Copy(io.Discard, io.LimitReader(response.Body, 4096))
	response.Body.Close()
	return response.StatusCode == http.StatusOK
}

func agentCommand() (*exec.Cmd, error) {
	root := executableDir()
	pythonw := filepath.Join(root, "runtime", "pythonw.exe")
	script := filepath.Join(root, "app", "main.py")
	if _, err := os.Stat(pythonw); err != nil {
		return nil, fmt.Errorf("missing runtime: %w", err)
	}
	if _, err := os.Stat(script); err != nil {
		return nil, fmt.Errorf("missing agent: %w", err)
	}
	cmd := exec.Command(pythonw, script, "--agent")
	cmd.Dir = filepath.Join(root, "app")
	cmd.Env = append(os.Environ(), "PYTHONUTF8=1", "PYTHONDONTWRITEBYTECODE=1")
	cmd.SysProcAttr = &syscall.SysProcAttr{HideWindow: true, CreationFlags: 0x08000000}
	return cmd, nil
}

func attachKillOnCloseJob(pid int) uintptr {
	job, _, _ := procCreateJobObject.Call(0, 0)
	if job == 0 {
		log.Printf("cannot create agent job object")
		return 0
	}
	info := jobObjectExtendedLimitInformationStruct{}
	info.BasicLimitInformation.LimitFlags = jobObjectLimitKillOnJobClose
	ret, _, _ := procSetInformationJobObject.Call(
		job,
		jobObjectExtendedLimitInformation,
		uintptr(unsafe.Pointer(&info)),
		unsafe.Sizeof(info),
	)
	if ret == 0 {
		log.Printf("cannot configure agent job object")
		procCloseHandle.Call(job)
		return 0
	}
	process, _, _ := procOpenProcess.Call(processSetQuota|processTerminate, 0, uintptr(pid))
	if process == 0 {
		log.Printf("cannot open agent process for job assignment pid=%d", pid)
		procCloseHandle.Call(job)
		return 0
	}
	defer procCloseHandle.Call(process)
	ret, _, _ = procAssignProcessToJob.Call(job, process)
	if ret == 0 {
		log.Printf("cannot assign agent to kill-on-close job pid=%d", pid)
		procCloseHandle.Call(job)
		return 0
	}
	return job
}

func superviseAgent(stop <-chan struct{}) {
	client := healthClient()
	for {
		select {
		case <-stop:
			return
		default:
		}
		cmd, err := agentCommand()
		if err != nil {
			log.Printf("cannot create agent command: %v", err)
			if !sleepOrStop(stop, 10*time.Second) {
				return
			}
			continue
		}
		if err := cmd.Start(); err != nil {
			log.Printf("cannot start agent: %v", err)
			if !sleepOrStop(stop, 10*time.Second) {
				return
			}
			continue
		}
		log.Printf("agent started pid=%d", cmd.Process.Pid)
		job := attachKillOnCloseJob(cmd.Process.Pid)
		closeJob := func() {
			if job != 0 {
				procCloseHandle.Call(job)
				job = 0
			}
		}
		waitCh := make(chan error, 1)
		go func() { waitCh <- cmd.Wait() }()
		ticker := time.NewTicker(5 * time.Second)
		graceUntil := time.Now().Add(15 * time.Second)
		failures := 0
		restart := false
		for !restart {
			select {
			case <-stop:
				ticker.Stop()
				_ = cmd.Process.Kill()
				select {
				case <-waitCh:
				case <-time.After(5 * time.Second):
				}
				closeJob()
				log.Printf("service stopping")
				return
			case err := <-waitCh:
				ticker.Stop()
				log.Printf("agent exited: %v", err)
				closeJob()
				restart = true
			case <-ticker.C:
				if time.Now().Before(graceUntil) {
					continue
				}
				if healthOK(client) {
					failures = 0
				} else {
					failures++
					log.Printf("agent health probe failed (%d/3)", failures)
					if failures >= 3 {
						ticker.Stop()
						log.Printf("agent unresponsive, terminating pid=%d", cmd.Process.Pid)
						_ = cmd.Process.Kill()
						select {
						case <-waitCh:
						case <-time.After(5 * time.Second):
						}
						closeJob()
						restart = true
					}
				}
			}
		}
		if !sleepOrStop(stop, 3*time.Second) {
			return
		}
	}
}

func sleepOrStop(stop <-chan struct{}, duration time.Duration) bool {
	timer := time.NewTimer(duration)
	defer timer.Stop()
	select {
	case <-stop:
		return false
	case <-timer.C:
		return true
	}
}

func currentUsername() string {
	size := uint32(256)
	buffer := make([]uint16, size)
	ret, _, _ := procGetUserName.Call(
		uintptr(unsafe.Pointer(&buffer[0])), uintptr(unsafe.Pointer(&size)),
	)
	if ret == 0 || size == 0 {
		return ""
	}
	end := int(size - 1)
	if end > len(buffer) {
		end = len(buffer)
	}
	return string(utf16.Decode(buffer[:end]))
}

func shortUser(value string) string {
	parts := strings.Split(value, `\`)
	return strings.ToLower(strings.TrimSpace(parts[len(parts)-1]))
}

func timerHTTPClient() *http.Client {
	transport := &http.Transport{
		TLSClientConfig:   &tls.Config{InsecureSkipVerify: true}, // loopback-only endpoint
		DisableKeepAlives: true,
	}
	return &http.Client{Timeout: 3 * time.Second, Transport: transport}
}

func fetchTimerStatus(client *http.Client) (*timerStatus, error) {
	response, err := client.Get("https://127.0.0.1:8443/api/timer/status")
	if err != nil {
		return nil, err
	}
	defer response.Body.Close()
	if response.StatusCode != http.StatusOK {
		return nil, fmt.Errorf("status %d", response.StatusCode)
	}
	var result timerStatus
	if err := json.NewDecoder(io.LimitReader(response.Body, 64*1024)).Decode(&result); err != nil {
		return nil, err
	}
	return &result, nil
}

func sendHeartbeat(client *http.Client) {
	values := url.Values{"pid": {fmt.Sprintf("%d", os.Getpid())}}
	response, err := client.PostForm("https://127.0.0.1:8443/api/timer/heartbeat", values)
	if err == nil {
		_, _ = io.Copy(io.Discard, io.LimitReader(response.Body, 1024))
		response.Body.Close()
	}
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

func timerWndProc(hwnd uintptr, msg uint32, wparam, lparam uintptr) uintptr {
	switch msg {
	case wmCreate:
		mainWnd = hwnd
		createControl("STATIC", "FAMILY TIME GUARD", wsVisible|wsChild, 24, 18, 310, 24, hwnd, 0)
		createControl("STATIC", "Pozostały czas na dziś", wsVisible|wsChild, 24, 52, 310, 24, hwnd, 0)
		counterLabel = createControl("STATIC", "--:--:--", wsVisible|wsChild, 24, 80, 310, 55, hwnd, 0)
		statusLabel = createControl("STATIC", "Łączenie z usługą...", wsVisible|wsChild, 24, 137, 310, 25, hwnd, 0)
		createControl("BUTTON", "Minimalizuj", wsVisible|wsChild|wsTabStop|bsPushButton, 115, 170, 125, 32, hwnd, idMinimize)
		procSetTimer.Call(hwnd, 1, 250, 0)
		return 0
	case wmCommand:
		if uint16(wparam&0xffff) == idMinimize {
			procShowWindow.Call(hwnd, swMinimize)
		}
		return 0
	case wmClose:
		procShowWindow.Call(hwnd, swMinimize)
		return 0
	case wmTimer:
		timerStateMu.Lock()
		timerUIAt = time.Now()
		state := timerState
		seen := timerSeenAt
		timerStateMu.Unlock()
		if state == nil || time.Since(seen) > 8*time.Second {
			setText(counterLabel, "--:--:--")
			setText(statusLabel, "Brak połączenia z usługą. Ponawianie...")
			return 0
		}
		remaining := state.RemainingSeconds
		if remaining < 0 {
			remaining = 0
		}
		setText(counterLabel, fmt.Sprintf("%02d:%02d:%02d", remaining/3600, (remaining%3600)/60, remaining%60))
		if state.LockedByPolicy {
			setText(statusLabel, "Czas minął lub administrator włączył blokadę")
			procLockWorkStation.Call()
		} else {
			setText(statusLabel, fmt.Sprintf("Wykorzystano: %d min", state.UsageSeconds/60))
			for _, threshold := range []int{1, 5, 15} {
				key := fmt.Sprintf("%s-%d", state.Day, threshold)
				if remaining > 0 && remaining <= threshold*60 && !timerWarnings[key] {
					timerWarnings[key] = true
					text := fmt.Sprintf("Pozostało maksymalnie %d minut. Zapisz swoją pracę przed końcem czasu.", threshold)
					procShowWindow.Call(hwnd, swShow)
					procMessageBox.Call(hwnd, uintptr(unsafe.Pointer(wide(text))), uintptr(unsafe.Pointer(wide("Family Time Guard"))), mbOK|mbIconWarning|mbTopmost)
					break
				}
			}
		}
		return 0
	case wmAppState:
		return 0
	case wmDestroy:
		procKillTimer.Call(hwnd, 1)
		procPostQuitMessage.Call(0)
		return 0
	}
	ret, _, _ := procDefWindowProc.Call(hwnd, uintptr(msg), wparam, lparam)
	return ret
}

func runTimer() int {
	mutexName := "Local\\FamilyTimeGuardTimer_" + shortUser(currentUsername())
	mutex, _, _ := procCreateMutex.Call(0, 0, uintptr(unsafe.Pointer(wide(mutexName))))
	lastError, _, _ := procGetLastError.Call()
	if lastError == errorAlreadyExist {
		if mutex != 0 {
			procCloseHandle.Call(mutex)
		}
		return 0
	}
	if mutex != 0 {
		defer procCloseHandle.Call(mutex)
	}

	runtime.LockOSThread()
	instance, _, _ := procGetModuleHandle.Call(0)
	className := wide("FamilyTimeGuardTimer13")
	windowProcCB = syscall.NewCallback(timerWndProc)
	cursor, _, _ := procLoadCursor.Call(0, 32512)
	wc := wndClassEx{
		Size: uint32(unsafe.Sizeof(wndClassEx{})), WndProc: windowProcCB,
		Instance: instance, Cursor: cursor, Background: colorWindow + 1,
		ClassName: className,
	}
	registered, _, _ := procRegisterClassEx.Call(uintptr(unsafe.Pointer(&wc)))
	if registered == 0 {
		return 2
	}
	mainWnd, _, _ = procCreateWindowEx.Call(
		0,
		uintptr(unsafe.Pointer(className)),
		uintptr(unsafe.Pointer(wide("Family Time Guard"))),
		wsCaption|wsSysMenu|wsMinimizeBox|wsVisible,
		1100, 650, 380, 260,
		0, 0, instance, 0,
	)
	if mainWnd == 0 {
		return 2
	}
	procShowWindow.Call(mainWnd, swShow)
	procUpdateWindow.Call(mainWnd)

	timerCurrent = currentUsername()
	timerStateMu.Lock()
	timerUIAt = time.Now()
	timerStateMu.Unlock()
	stop := make(chan struct{})
	go func() {
		client := timerHTTPClient()
		lastHeartbeat := time.Time{}
		for {
			select {
			case <-stop:
				return
			default:
			}
			state, err := fetchTimerStatus(client)
			if err == nil {
				if shortUser(timerCurrent) != shortUser(state.ChildUser) {
					procDestroyWindow.Call(mainWnd)
					return
				}
				timerStateMu.Lock()
				timerState = state
				timerSeenAt = time.Now()
				uiRecent := time.Since(timerUIAt) < 4*time.Second
				timerStateMu.Unlock()
				if uiRecent && time.Since(lastHeartbeat) > 4*time.Second {
					sendHeartbeat(client)
					lastHeartbeat = time.Now()
				}
				procPostMessage.Call(mainWnd, wmAppState, 0, 0)
			}
			time.Sleep(time.Second)
		}
	}()

	var msg message
	for {
		n, _, _ := procGetMessage.Call(uintptr(unsafe.Pointer(&msg)), 0, 0, 0)
		if int32(n) <= 0 {
			break
		}
		procTranslateMessage.Call(uintptr(unsafe.Pointer(&msg)))
		procDispatchMessage.Call(uintptr(unsafe.Pointer(&msg)))
	}
	close(stop)
	return 0
}

func main() {
	runtime.LockOSThread()
	if len(os.Args) > 1 {
		switch os.Args[1] {
		case "--service":
			configureServiceLog()
			log.Printf("service process launched, host version %s", appVersion)
			if err := runAsService(); err != nil {
				log.Printf("service dispatcher failed: %v", err)
			}
			return
		case "--timer":
			os.Exit(runTimer())
		case "--lock":
			ret, _, _ := procLockWorkStation.Call()
			if ret == 0 {
				os.Exit(1)
			}
			return
		case "--self-test-service":
			if err := serviceCallbackSelfTest(); err != nil {
				configureServiceLog()
				log.Printf("%v", err)
				os.Exit(2)
			}
			return
		case "--version":
			return
		}
	}
	os.Exit(runTimer())
}
