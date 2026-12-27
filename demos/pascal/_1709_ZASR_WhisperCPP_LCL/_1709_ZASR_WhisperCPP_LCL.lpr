program _1709_ZASR_WhisperCPP_LCL;

{ Demo 1709 - zASR-WhisperCPP x LingoFuse speech-to-text self check
  (LCL version of the Q porting series).

  Ten checks, in deployment order:
    1. service_ready         manager finds/starts asr_lf_service.py, App ASR answers
    2. client_connect        Pascal client attaches to ipc:asr and sees asr.info
    3. info                  service reports App ASR and at least one model
    4. list_models           whisper-large-v3-turbo-ggml is listed
    5. list_languages        language catalogue has at least 50 entries
    6. transcribe_whispercpp audio is transcribed to non-empty text
    7. error_unknown_model   bad model returns ok=false / UNKNOWN_MODEL
    8. error_missing_audio   missing audio returns ok=false / AUDIO_NOT_FOUND
    9. model_ready           whisper-large-v3-turbo-ggml status is ready
   10. service_stopped       a service started by this demo stops cleanly

  Command line:
    --auto                    run all checks, screenshot, write files, exit
    --endpoint=ipc:asr        LingoFuse endpoint
    --audio=zh.mp3            audio file (relative to the exe or absolute)
    --language=zh|auto|en|ja|ko|yue requested language hint
    --no-itn                  accepted for API compatibility; whisper.cpp has no separate ITN stage
    --keep-service            keep a service started by this demo running }

{$mode objfpc}{$H+}
{$CODEPAGE UTF8}

uses
  {$IFDEF UNIX}
  cthreads,
  {$ENDIF}
  SysUtils, Classes, Interfaces, Forms,
  _1709_ZASR_WhisperCPP_LCLForm;
{$R *.res}

var
  Path, Msg: string;
begin
  Path := ExtractFilePath(ParamStr(0)) + '_1709_ZASR_WhisperCPP_LCL_boot_error.txt';
  if FileExists(Path) then
    try
      DeleteFile(Path);
    except
    end;

  RequireDerivedFormResource := True;
  Application.Scaled := True;
  Application.Initialize;
  Application.Title := 'zASR-WhisperCPP 1709 Self-Test';
  try
    Application.CreateForm(TASRDemoForm, ASRDemoForm);
    Application.Run;
  except
    on e: Exception do
      begin
        try
          with TFileStream.Create(Path, fmCreate) do
            try
              Msg := e.ClassName + ': ' + e.Message + #13#10;
              WriteBuffer(Msg[1], Length(Msg));
            finally
              Free;
            end;
        except
        end;
      end;
  end;
end.