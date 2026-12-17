; Glint — Boutique Warm / Light Inno Setup 6.7 Installer
#define MyAppName "Glint"
#define MyAppVersion "0.1.0"
#define MyAppPublisher "Glint"
#define MyAppURL "https://github.com/TheRealSaiTama/Glint"
#define MyAppExeName "Glint.exe"

[Setup]
AppId={{8F6D7C3E-9C4B-4F31-9B12-1E6C8F4B2A01}
AppName={#MyAppName}
AppVersion={#MyAppVersion}
AppVerName={#MyAppName} {#MyAppVersion}
AppPublisher={#MyAppPublisher}
AppPublisherURL={#MyAppURL}
AppSupportURL={#MyAppURL}
DefaultDirName={localappdata}\Programs\{#MyAppName}
DefaultGroupName={#MyAppName}
ArchitecturesAllowed=x64compatible
ArchitecturesInstallIn64BitMode=x64compatible
DisableWelcomePage=no
DisableDirPage=yes
DisableProgramGroupPage=yes
DisableReadyPage=yes
PrivilegesRequired=lowest
OutputDir=D:\Projects\Glint\dist
OutputBaseFilename=GlintSetup-{#MyAppVersion}
SetupIconFile=D:\Projects\Glint\packaging\assets\glint.ico
UninstallDisplayIcon={app}\{#MyAppExeName}

; Always-warm light theme (even on dark-mode Windows 11), custom warm alabaster canvas & ambient glow
WizardStyle=modern windows11 includetitlebar hidebevels excludelightcontrols
WizardSizePercent=128,124
WizardBackColor=#FAF7F1
WizardBackImageFile=D:\Projects\Glint\packaging\assets\wizard-backdrop.png
WizardBackImageOpacity=235
WizardImageFile=D:\Projects\Glint\packaging\assets\wizard-side.png
WizardSmallImageFile=D:\Projects\Glint\packaging\assets\wizard-small.png

Compression=lzma2
SolidCompression=yes
CloseApplications=yes
RestartApplications=no

[Languages]
Name: "english"; MessagesFile: "compiler:Default.isl"

[Messages]
SetupWindowTitle=Glint Setup
ButtonNext=&Continue
ButtonBack=&Back
ButtonInstall=&Install Glint
ButtonFinish=&Finish
WelcomeLabel1=Meet Glint.
WelcomeLabel2=Glint floats quietly beside your pointer as a warm Soft Pearl thinking lens — solving questions directly, analyzing metrics and statements, and explaining code in a blink.%n%n• Full-screen understanding + exact cursor-line precision%n• Soft Pearl 120fps click-through card that never steals focus%n• Installs cleanly to your user folder (no admin prompt required)
ClickNext=Click Continue to personalize your keys and shortcuts.
FinishedHeadingLabel=Glint is ready at your cursor.
FinishedLabelNoIcons=Setup is complete.%n%n• Rest your cursor on any question, statement, or metric line (~0.2s) for instant analysis.%n• Press Alt + G (or Ctrl + Shift + Space) anytime to toggle Glint On or Off.%n• Press Alt + S to pin an answer card in place while you move your mouse to type.
FinishedLabel=Setup is complete.%n%n• Rest your cursor on any question, statement, or metric line (~0.2s) for instant analysis.%n• Press Alt + G (or Ctrl + Shift + Space) anytime to toggle Glint On or Off.%n• Press Alt + S to pin an answer card in place while you move your mouse to type.
ClickFinish=Leave "Launch Glint now" checked below to start Glint immediately.

[Files]
Source: "D:\Projects\Glint\packaging\assets\shortcuts-card.png"; Flags: dontcopy noencryption
Source: "D:\Projects\Glint\dist\Glint.exe"; DestDir: "{app}"; Flags: ignoreversion
Source: "D:\Projects\Glint\.env.example"; DestDir: "{app}"; Flags: ignoreversion
Source: "D:\Projects\Glint\README.md"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
Name: "{group}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"
Name: "{group}\Uninstall {#MyAppName}"; Filename: "{uninstallexe}"
Name: "{autodesktop}\{#MyAppName}"; Filename: "{app}\{#MyAppExeName}"; Check: ShouldCreateDesktopIcon

[Registry]
Root: HKCU; Subkey: "Software\Microsoft\Windows\CurrentVersion\Run"; ValueType: string; ValueName: "Glint"; ValueData: """{app}\{#MyAppExeName}"""; Flags: uninsdeletevalue; Check: ShouldEnableAutostart

[Run]
Filename: "{app}\{#MyAppExeName}"; Description: "Launch Glint now"; Flags: nowait postinstall skipifsilent

[Code]
var
  ConfigPage: TWizardPage;
  GroqEdit: TNewEdit;
  GeminiEdit: TNewEdit;
  ShowKeysButton: TNewButton;
  KeysMasked: Boolean;
  EnvStatusLabel: TNewStaticText;
  ShortcutsCardImg: TBitmapImage;
  AutostartCheck: TNewCheckBox;
  DesktopCheck: TNewCheckBox;
  InstallPathLink: TNewLinkLabel;

procedure StyleWarmLabel(Lbl: TNewStaticText; FontName: string; FontSize: Integer; HexColor: string; Bold: Boolean);
begin
  Lbl.StyleElements := Lbl.StyleElements - [seFont];
  Lbl.Font.Name := FontName;
  Lbl.Font.Size := FontSize;
  Lbl.Font.Color := StrToColor(HexColor);
  if Bold then
    Lbl.Font.Style := [fsBold]
  else
    Lbl.Font.Style := [];
end;

function StripQuotes(const S: string): string;
var
  R: string;
begin
  R := Trim(S);
  if (Length(R) >= 2) and (((R[1] = '"') and (R[Length(R)] = '"')) or ((R[1] = '''') and (R[Length(R)] = ''''))) then
    R := Copy(R, 2, Length(R) - 2);
  Result := R;
end;

function TryLoadEnvKeys(const FilePath: string; var OutGroq, OutGemini: string): Boolean;
var
  Lines: TArrayOfString;
  I, EqPos: Integer;
  Line, K, V: string;
begin
  Result := False;
  if not FileExists(FilePath) then
    Exit;
  if not LoadStringsFromFile(FilePath, Lines) then
    Exit;

  for I := 0 to GetArrayLength(Lines) - 1 do
  begin
    Line := Trim(Lines[I]);
    if (Line = '') or (Line[1] = '#') then
      Continue;
    EqPos := Pos('=', Line);
    if EqPos <= 1 then
      Continue;
    K := Trim(Copy(Line, 1, EqPos - 1));
    V := StripQuotes(Copy(Line, EqPos + 1, Length(Line) - EqPos));
    if (V = '') or (Pos('your_', Lowercase(V)) = 1) then
      Continue;
    if (K = 'GROQ_API_KEY') or ((K = 'GLINT_API_KEY') and (OutGroq = '')) then
    begin
      OutGroq := V;
      Result := True;
    end
    else if (K = 'GEMINI_API_KEY') or (K = 'GOOGLE_API_KEY') then
    begin
      OutGemini := V;
      Result := True;
    end;
  end;
end;

procedure RefreshInstallPathCaption;
begin
  if InstallPathLink <> nil then
    InstallPathLink.Caption :=
      'Install folder: ' + WizardForm.DirEdit.Text + '   <a id="changedir">Change…</a>';
end;

procedure OnToggleMaskClick(Sender: TObject);
begin
  KeysMasked := not KeysMasked;
  if KeysMasked then
  begin
    GroqEdit.PasswordChar := '•';
    GeminiEdit.PasswordChar := '•';
    ShowKeysButton.Caption := 'Show';
  end
  else
  begin
    GroqEdit.PasswordChar := #0;
    GeminiEdit.PasswordChar := #0;
    ShowKeysButton.Caption := 'Hide';
  end;
end;

procedure OnLinkClick(Sender: TObject; const Link: string; LinkType: TSysLinkType);
var
  ErrCode: Integer;
  ChosenDir: string;
begin
  if Link = 'groq' then
    ShellExecAsOriginalUser('open', 'https://console.groq.com/keys', '', '', SW_SHOWNORMAL, ewNoWait, ErrCode)
  else if Link = 'gemini' then
    ShellExecAsOriginalUser('open', 'https://aistudio.google.com/app/apikey', '', '', SW_SHOWNORMAL, ewNoWait, ErrCode)
  else if Link = 'changedir' then
  begin
    ChosenDir := WizardForm.DirEdit.Text;
    if BrowseForFolder('Choose where to install Glint:', ChosenDir, True) then
    begin
      WizardForm.DirEdit.Text := ChosenDir;
      RefreshInstallPathCaption;
    end;
  end;
end;

procedure BuildPersonalizePage;
var
  GroqLabel, GeminiLabel, ShortcutsHeader: TNewStaticText;
  GroqLink, GeminiLink: TNewLinkLabel;
  CardPngPath: string;
  PreGroq, PreGemini: string;
  FoundExisting: Boolean;
begin
  ConfigPage := CreateCustomPage(
    wpWelcome,
    'Personalize Glint',
    'Connect your fast AI engine keys and review your global keyboard shortcuts.'
  );

  { Row 1: Groq primary engine key }
  GroqLabel := TNewStaticText.Create(ConfigPage);
  GroqLabel.Parent := ConfigPage.Surface;
  GroqLabel.Left := 0;
  GroqLabel.Top := ScaleY(2);
  GroqLabel.Caption := 'Groq API Key  (Primary LPU · qwen/qwen3.8-27b)';
  StyleWarmLabel(GroqLabel, 'Segoe UI Semibold', 9, '#261E17', False);

  GroqLink := TNewLinkLabel.Create(ConfigPage);
  GroqLink.Parent := ConfigPage.Surface;
  GroqLink.AutoSize := False;
  GroqLink.Width := ScaleX(162);
  GroqLink.Height := ScaleY(18);
  GroqLink.Caption := '<a id="groq">Get free key (console.groq.com)</a>';
  GroqLink.Top := ScaleY(2);
  GroqLink.Left := ConfigPage.SurfaceWidth - GroqLink.Width;
  GroqLink.OnLinkClick := @OnLinkClick;

  GroqEdit := TNewEdit.Create(ConfigPage);
  GroqEdit.Parent := ConfigPage.Surface;
  GroqEdit.Left := 0;
  GroqEdit.Top := ScaleY(22);
  GroqEdit.Width := ConfigPage.SurfaceWidth - ScaleX(76);
  GroqEdit.Height := ScaleY(24);
  GroqEdit.Font.Name := 'Consolas';
  GroqEdit.Font.Size := 9;
  GroqEdit.PasswordChar := '•';

  ShowKeysButton := TNewButton.Create(ConfigPage);
  ShowKeysButton.Parent := ConfigPage.Surface;
  ShowKeysButton.Left := GroqEdit.Left + GroqEdit.Width + ScaleX(8);
  ShowKeysButton.Top := ScaleY(21);
  ShowKeysButton.Width := ScaleX(68);
  ShowKeysButton.Height := ScaleY(25);
  ShowKeysButton.Caption := 'Show';
  ShowKeysButton.OnClick := @OnToggleMaskClick;
  KeysMasked := True;

  { Row 2: Optional Gemini 3.1 Flash-Lite backup key }
  GeminiLabel := TNewStaticText.Create(ConfigPage);
  GeminiLabel.Parent := ConfigPage.Surface;
  GeminiLabel.Left := 0;
  GeminiLabel.Top := ScaleY(54);
  GeminiLabel.Caption := 'Gemini Backup Key  (Optional 429 Failover · gemini-3.1-flash-lite)';
  StyleWarmLabel(GeminiLabel, 'Segoe UI Semibold', 9, '#261E17', False);

  GeminiLink := TNewLinkLabel.Create(ConfigPage);
  GeminiLink.Parent := ConfigPage.Surface;
  GeminiLink.AutoSize := False;
  GeminiLink.Width := ScaleX(148);
  GeminiLink.Height := ScaleY(18);
  GeminiLink.Caption := '<a id="gemini">Get key (Google AI Studio)</a>';
  GeminiLink.Top := ScaleY(54);
  GeminiLink.Left := ConfigPage.SurfaceWidth - GeminiLink.Width;
  GeminiLink.OnLinkClick := @OnLinkClick;

  GeminiEdit := TNewEdit.Create(ConfigPage);
  GeminiEdit.Parent := ConfigPage.Surface;
  GeminiEdit.Left := 0;
  GeminiEdit.Top := ScaleY(74);
  GeminiEdit.Width := ConfigPage.SurfaceWidth;
  GeminiEdit.Height := ScaleY(24);
  GeminiEdit.Font.Name := 'Consolas';
  GeminiEdit.Font.Size := 9;
  GeminiEdit.PasswordChar := '•';

  { Auto-detect existing .env at runtime (from previous install or beside Setup exe) }
  PreGroq := '';
  PreGemini := '';
  FoundExisting :=
    TryLoadEnvKeys(AddBackslash(WizardDirValue) + '.env', PreGroq, PreGemini) or
    TryLoadEnvKeys(ExpandConstant('{src}\.env'), PreGroq, PreGemini) or
    TryLoadEnvKeys(ExpandConstant('{src}\..\.env'), PreGroq, PreGemini);

  if PreGroq <> '' then
    GroqEdit.Text := PreGroq;
  if PreGemini <> '' then
    GeminiEdit.Text := PreGemini;

  EnvStatusLabel := TNewStaticText.Create(ConfigPage);
  EnvStatusLabel.Parent := ConfigPage.Surface;
  EnvStatusLabel.Left := 0;
  EnvStatusLabel.Top := ScaleY(102);
  if FoundExisting then
  begin
    EnvStatusLabel.Caption := '✓ Existing API keys detected locally and pre-loaded — ready to install.';
    StyleWarmLabel(EnvStatusLabel, 'Segoe UI Semibold', 8, '#9E4B19', False);
  end
  else
  begin
    EnvStatusLabel.Caption := 'Keys are stored locally in your Glint folder (.env) and can be updated anytime.';
    StyleWarmLabel(EnvStatusLabel, 'Segoe UI', 8, '#7D7061', False);
  end;

  { Row 3: Soft Pearl Shortcuts Card }
  ShortcutsHeader := TNewStaticText.Create(ConfigPage);
  ShortcutsHeader.Parent := ConfigPage.Surface;
  ShortcutsHeader.Left := 0;
  ShortcutsHeader.Top := ScaleY(125);
  ShortcutsHeader.Caption := 'GLOBAL SHORTCUTS';
  StyleWarmLabel(ShortcutsHeader, 'Segoe UI Semibold', 8, '#B8591E', False);

  CardPngPath := ExpandConstant('{tmp}\shortcuts-card.png');
  ExtractTemporaryFile('shortcuts-card.png');

  ShortcutsCardImg := TBitmapImage.Create(ConfigPage);
  ShortcutsCardImg.Parent := ConfigPage.Surface;
  ShortcutsCardImg.BackColor := clNone;
  ShortcutsCardImg.Stretch := True;
  ShortcutsCardImg.Left := 0;
  ShortcutsCardImg.Top := ScaleY(142);
  ShortcutsCardImg.Width := ConfigPage.SurfaceWidth;
  ShortcutsCardImg.Height := ScaleY(96);
  ShortcutsCardImg.PngImage.LoadFromFile(CardPngPath);

  { Row 4: Startup & Desktop Preferences + Install Path }
  AutostartCheck := TNewCheckBox.Create(ConfigPage);
  AutostartCheck.Parent := ConfigPage.Surface;
  AutostartCheck.Left := 0;
  AutostartCheck.Top := ScaleY(246);
  AutostartCheck.Width := (ConfigPage.SurfaceWidth div 2) + ScaleX(16);
  AutostartCheck.Height := ScaleY(20);
  AutostartCheck.Caption := 'Start Glint automatically when Windows signs in';
  AutostartCheck.Checked := True;

  DesktopCheck := TNewCheckBox.Create(ConfigPage);
  DesktopCheck.Parent := ConfigPage.Surface;
  DesktopCheck.Left := AutostartCheck.Left + AutostartCheck.Width + ScaleX(8);
  DesktopCheck.Top := ScaleY(246);
  DesktopCheck.Width := ConfigPage.SurfaceWidth - DesktopCheck.Left;
  DesktopCheck.Height := ScaleY(20);
  DesktopCheck.Caption := 'Create Desktop icon';
  DesktopCheck.Checked := False;

  InstallPathLink := TNewLinkLabel.Create(ConfigPage);
  InstallPathLink.Parent := ConfigPage.Surface;
  InstallPathLink.Left := 0;
  InstallPathLink.Top := ScaleY(272);
  InstallPathLink.Width := ConfigPage.SurfaceWidth;
  InstallPathLink.OnLinkClick := @OnLinkClick;
  RefreshInstallPathCaption;
end;

procedure InitializeWizard;
begin
  WizardForm.Font.Name := 'Segoe UI';

  StyleWarmLabel(WizardForm.WelcomeLabel1, 'Segoe UI Semibold', 21, '#261E17', False);
  WizardForm.WelcomeLabel1.AutoSize := True;
  WizardForm.WelcomeLabel2.Top := WizardForm.WelcomeLabel1.Top + WizardForm.WelcomeLabel1.Height + ScaleY(14);
  StyleWarmLabel(WizardForm.WelcomeLabel2, 'Segoe UI', 10, '#54483C', False);

  StyleWarmLabel(WizardForm.PageNameLabel, 'Segoe UI Semibold', 11, '#261E17', False);
  StyleWarmLabel(WizardForm.PageDescriptionLabel, 'Segoe UI', 9, '#6E6052', False);

  StyleWarmLabel(WizardForm.FinishedHeadingLabel, 'Segoe UI Semibold', 20, '#261E17', False);
  WizardForm.FinishedHeadingLabel.AdjustHeight;
  WizardForm.FinishedLabel.Top := WizardForm.FinishedHeadingLabel.Top + WizardForm.FinishedHeadingLabel.Height + ScaleY(12);
  StyleWarmLabel(WizardForm.FinishedLabel, 'Segoe UI', 10, '#54483C', False);

  BuildPersonalizePage;
end;

procedure CurPageChanged(CurPageID: Integer);
begin
  if (ConfigPage <> nil) and (CurPageID = ConfigPage.ID) then
  begin
    RefreshInstallPathCaption;
    WizardForm.NextButton.Caption := '&Install Glint';
  end;
end;

procedure WriteGlintEnvFile;
var
  EnvPath, GKey, GemKey, Body: string;
  Lines: TArrayOfString;
begin
  EnvPath := ExpandConstant('{app}\.env');
  GKey := Trim(GroqEdit.Text);
  GemKey := Trim(GeminiEdit.Text);

  // If user left both empty and an existing .env is already in the install folder, preserve it
  if (GKey = '') and (GemKey = '') and FileExists(EnvPath) then
    Exit;

  if (GKey = '') and (GemKey <> '') then
  begin
    SetArrayLength(Lines, 6);
    Lines[0] := '# Glint configuration (generated by Glint Setup)';
    Lines[1] := 'GLINT_PROVIDER=gemini';
    Lines[2] := 'GEMINI_API_KEY=' + GemKey;
    Lines[3] := 'GLINT_MODEL=gemini-3.1-flash-lite';
    Lines[4] := 'GLINT_HOTKEY=alt+g';
    Lines[5] := 'GLINT_PIN_HOTKEY=alt+s';
  end
  else
  begin
    if GKey = '' then
      GKey := 'your_groq_key_here';
    SetArrayLength(Lines, 8);
    Lines[0] := '# Glint configuration (generated by Glint Setup)';
    Lines[1] := 'GLINT_PROVIDER=groq';
    Lines[2] := 'GROQ_API_KEY=' + GKey;
    Lines[3] := 'GLINT_MODEL=qwen/qwen3.8-27b';
    if GemKey <> '' then
      Lines[4] := 'GEMINI_API_KEY=' + GemKey
    else
      Lines[4] := '# GEMINI_API_KEY=your_gemini_key_here';
    Lines[5] := '';
    Lines[6] := 'GLINT_HOTKEY=alt+g';
    Lines[7] := 'GLINT_PIN_HOTKEY=alt+s';
  end;

  Body :=
    Lines[0] + #13#10 +
    Lines[1] + #13#10 +
    Lines[2] + #13#10 +
    Lines[3] + #13#10 +
    Lines[4] + #13#10 +
    Lines[5];
  if GetArrayLength(Lines) > 6 then
    Body := Body + #13#10 + Lines[6] + #13#10 + Lines[7] + #13#10
  else
    Body := Body + #13#10;

  SaveStringToFile(EnvPath, Body, False);
end;

function ShouldEnableAutostart: Boolean;
begin
  Result := (AutostartCheck <> nil) and AutostartCheck.Checked;
end;

function ShouldCreateDesktopIcon: Boolean;
begin
  Result := (DesktopCheck <> nil) and DesktopCheck.Checked;
end;

procedure CurStepChanged(CurStep: TSetupStep);
var
  ResultCode: Integer;
begin
  if CurStep = ssInstall then
  begin
    Exec('taskkill.exe', '/F /IM Glint.exe', '', SW_HIDE, ewWaitUntilTerminated, ResultCode);
  end;
  if CurStep = ssPostInstall then
  begin
    WriteGlintEnvFile;
    if not ShouldEnableAutostart then
      RegDeleteValue(HKCU, 'Software\Microsoft\Windows\CurrentVersion\Run', 'Glint');
  end;
end;
