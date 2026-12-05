#!/usr/bin/env python3
"""
Sinh file Apple Shortcut unsigned (binary plist) cho Ryo Video.
(Để ký số thành file cài 1 chạm trên iOS, chạy trên máy Mac thật:
    shortcuts sign --mode anyone --input RyoVideo_unsigned.shortcut --output RyoVideo.shortcut
Hoặc lắp nhanh 1 lần trên iPhone theo hướng dẫn trong README.md rồi Share iCloud Link.)

Repo: https://github.com/thanhpk6120/ryo_video
"""

from __future__ import annotations

import argparse
import plistlib
import uuid
from pathlib import Path
from typing import Any, Dict, List


OBJ_REPLACE = "\uFFFC"


def new_uuid() -> str:
    return str(uuid.uuid4()).upper()


def output_ref(
    action_uuid: str,
    output_name: str,
    aggrandizements: List[Dict[str, Any]] | None = None,
) -> Dict[str, Any]:
    val: Dict[str, Any] = {
        "Type": "ActionOutput",
        "OutputUUID": action_uuid,
        "OutputName": output_name,
    }
    if aggrandizements:
        val["Aggrandizements"] = aggrandizements
    return {"Value": val, "WFSerializationType": "WFTextTokenAttachment"}


def shortcut_input_ref() -> Dict[str, Any]:
    return {
        "Value": {"Type": "ExtensionInput"},
        "WFSerializationType": "WFTextTokenAttachment",
    }


def repeat_item_ref() -> Dict[str, Any]:
    return {
        "Value": {"Type": "Variable", "VariableName": "Repeat Item"},
        "WFSerializationType": "WFTextTokenAttachment",
    }


def as_text_aggrandizement() -> List[Dict[str, Any]]:
    return [
        {
            "Type": "WFCoercionVariableAggrandizement",
            "CoercionItemClass": "WFStringContentItem",
        }
    ]


def token_string(parts: List[str | Dict[str, Any]]) -> Dict[str, Any]:
    """
    Tạo WFTextTokenString từ danh sách trộn lẫn chuỗi thường và attachment dict.
    attachmentsByRange dùng NSRange đếm theo UTF-16 code units.
    """
    text_chunks: List[str] = []
    attachments: Dict[str, Dict[str, Any]] = {}
    pos = 0
    for part in parts:
        if isinstance(part, str):
            text_chunks.append(part)
            pos += len(part.encode("utf-16-le")) // 2
        else:
            text_chunks.append(OBJ_REPLACE)
            attachments[f"{{{pos}, 1}}"] = part
            pos += 1
    return {
        "Value": {
            "string": "".join(text_chunks),
            "attachmentsByRange": attachments,
        },
        "WFSerializationType": "WFTextTokenString",
    }


def build_ryo_video_shortcut() -> Dict[str, Any]:
    actions: List[Dict[str, Any]] = []

    # 1. List (6 chế độ hiển thị trực tiếp, không cần Dictionary)
    uuid_list = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.list",
            "WFWorkflowActionParameters": {
                "UUID": uuid_list,
                "WFItems": [
                    "best - Video tốt nhất",
                    "1080 - Video 1080p",
                    "720 - Video 720p",
                    "album - Album / Ảnh",
                    "audio - Chỉ tải Nhạc (MP3)",
                    "update - Cập nhật ngay",
                ],
            },
        }
    )

    # 2. Choose from List
    uuid_choose = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.choosefromlist",
            "WFWorkflowActionParameters": {
                "UUID": uuid_choose,
                "WFInput": output_ref(uuid_list, "List"),
                "WFChooseFromListActionPrompt": "Ryo Video — Chọn chế độ:",
            },
        }
    )

    # 3. Text (bọc Shortcut Input để Base64 Encode luôn mã hóa chuỗi văn bản, không fetch HTML)
    uuid_input_text = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.gettext",
            "WFWorkflowActionParameters": {
                "UUID": uuid_input_text,
                "WFTextActionText": token_string([shortcut_input_ref()["Value"]]),
            },
        }
    )

    # 4. Base64 Encode (Line Breaks: None)
    uuid_b64 = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.base64encode",
            "WFWorkflowActionParameters": {
                "UUID": uuid_b64,
                "WFInput": output_ref(uuid_input_text, "Text"),
                "WFBase64LineBreakMode": "None",
            },
        }
    )

    # 5. a-Shell Execute Command (Open Window: open / yes)
    shell_prefix = (
        "sh -c '"
        'R="${SHORTCUTS:-$HOME/Documents}/ryo_video_result.txt"; '
        'F="$HOME/Documents/ryo_video/ryo_video.py"; '
        'mkdir -p "$(dirname "$R")"; '
        'printf "%s\\n" "ERROR: Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log" > "$R"; '
        'if [ ! -s "$F" ]; then '
        'mkdir -p "$HOME/Documents/ryo_video/cookies" '
        '&& curl -fsSL "https://raw.githubusercontent.com/thanhpk6120/ryo_video/main/ryo_video.py" -o "$F.tmp" '
        '&& grep -q "def run_download(" "$F.tmp" '
        '&& python3 -m py_compile "$F.tmp" '
        '&& python3 -m pip install --upgrade --prefer-binary yt-dlp gallery-dl '
        '&& mv -f "$F.tmp" "$F" '
        '&& date +%s > "$HOME/Documents/ryo_video/.last_update" '
        '|| { rm -f "$F.tmp"; echo "ERROR: Cài đặt lần đầu thất bại. Kiểm tra mạng hoặc repo GitHub." > "$R"; exit 1; }; '
        "fi; "
        'python3 "$F" --mode="'
    )
    shell_mid = '" --input-b64="'
    shell_suffix = '"; true\' ; open shortcuts://'

    cmd_token = token_string(
        [
            shell_prefix,
            output_ref(uuid_choose, "Chosen Item", as_text_aggrandizement())["Value"],
            shell_mid,
            output_ref(uuid_b64, "Base64 Encoded", as_text_aggrandizement())["Value"],
            shell_suffix,
        ]
    )

    actions.append(
        {
            "WFWorkflowActionIdentifier": "AsheKube.app.a-Shell.ExecuteCommandIntent",
            "WFWorkflowActionParameters": {
                "ShowWhenRun": False,
                "keepGoing": True,
                "openWindow": "open",  # Enum value: open (hiển thị trên UI Shortcuts là "yes")
                "command": [cmd_token],
            },
        }
    )

    # 6. Wait to Return
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.waittoreturn",
            "WFWorkflowActionParameters": {},
        }
    )

    # 7. a-Shell Get File (ryo_video_result.txt)
    uuid_res_file = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "AsheKube.app.a-Shell.GetFileIntent",
            "WFWorkflowActionParameters": {
                "UUID": uuid_res_file,
                "ShowWhenRun": False,
                "fileName": "ryo_video_result.txt",
            },
        }
    )

    # 8. Get Text from Input
    uuid_res_text = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.detect.text",
            "WFWorkflowActionParameters": {
                "UUID": uuid_res_text,
                "WFInput": output_ref(uuid_res_file, "File"),
            },
        }
    )

    # 9. If Text does not have any value -> Alert + Stop
    grp_empty = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_empty,
                "WFControlFlowMode": 0,
                "WFCondition": 101,
                "WFInput": {
                    "Type": "Variable",
                    "Variable": output_ref(uuid_res_text, "Text"),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.alert",
            "WFWorkflowActionParameters": {
                "WFAlertActionTitle": "Tải thất bại",
                "WFAlertActionMessage": "Không nhận được kết quả từ a-Shell. Kiểm tra mạng hoặc xem a-Shell/ryo_video/last.log",
                "WFAlertActionCancelButtonShown": False,
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.exit",
            "WFWorkflowActionParameters": {},
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_empty,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 10. If Text begins with "ERROR:" -> Alert + Stop
    grp_err = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_err,
                "WFControlFlowMode": 0,
                "WFCondition": 8,
                "WFConditionalActionString": "ERROR:",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": output_ref(uuid_res_text, "Text"),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.alert",
            "WFWorkflowActionParameters": {
                "WFAlertActionTitle": "Tải thất bại",
                "WFAlertActionMessage": token_string([output_ref(uuid_res_text, "Text")["Value"]]),
                "WFAlertActionCancelButtonShown": False,
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.exit",
            "WFWorkflowActionParameters": {},
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_err,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 11. If Text begins with "OK:" -> Alert + Stop (update mode)
    grp_ok = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_ok,
                "WFControlFlowMode": 0,
                "WFCondition": 8,
                "WFConditionalActionString": "OK:",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": output_ref(uuid_res_text, "Text"),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.alert",
            "WFWorkflowActionParameters": {
                "WFAlertActionTitle": "Ryo Video",
                "WFAlertActionMessage": token_string([output_ref(uuid_res_text, "Text")["Value"]]),
                "WFAlertActionCancelButtonShown": False,
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.exit",
            "WFWorkflowActionParameters": {},
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_ok,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 12. Split Text by New Lines
    uuid_split = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.text.split",
            "WFWorkflowActionParameters": {
                "UUID": uuid_split,
                "text": output_ref(uuid_res_text, "Text"),
                "WFTextSeparator": "New Lines",
            },
        }
    )

    # 13. Repeat with Each -> Get File -> Save File (audio) / Save to Photo Album
    grp_repeat = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.repeat.each",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_repeat,
                "WFControlFlowMode": 0,
                "WFInput": output_ref(uuid_split, "Split Text"),
            },
        }
    )

    grp_has_item = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_has_item,
                "WFControlFlowMode": 0,
                "WFCondition": 100,
                "WFInput": {
                    "Type": "Variable",
                    "Variable": repeat_item_ref(),
                },
            },
        }
    )

    uuid_media_file = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "AsheKube.app.a-Shell.GetFileIntent",
            "WFWorkflowActionParameters": {
                "UUID": uuid_media_file,
                "ShowWhenRun": False,
                "fileName": token_string([repeat_item_ref()["Value"]]),
            },
        }
    )

    grp_is_audio = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_is_audio,
                "WFControlFlowMode": 0,
                "WFCondition": 8,  # begins with "audio"
                "WFConditionalActionString": "audio",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": output_ref(uuid_choose, "Chosen Item", as_text_aggrandizement()),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.documentpicker.save",
            "WFWorkflowActionParameters": {
                "WFInput": output_ref(uuid_media_file, "File"),
                "WFAskWhereToSave": True,
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_is_audio,
                "WFControlFlowMode": 1,
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.savetocameraroll",
            "WFWorkflowActionParameters": {
                "WFInput": output_ref(uuid_media_file, "File"),
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_is_audio,
                "WFControlFlowMode": 2,
            },
        }
    )

    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_has_item,
                "WFControlFlowMode": 2,
            },
        }
    )

    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.repeat.each",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_repeat,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 14. Show Notification
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.notification",
            "WFWorkflowActionParameters": {
                "WFNotificationActionTitle": "Ryo Video",
                "WFNotificationActionBody": "Đã tải xong!",
            },
        }
    )

    return {
        "WFWorkflowActions": actions,
        "WFWorkflowClientVersion": "2605.0.5",
        "WFWorkflowHasOutputFallback": False,
        "WFWorkflowHasShortcutInputVariables": True,
        "WFWorkflowIcon": {
            "WFWorkflowIconGlyphNumber": 59761,
            "WFWorkflowIconStartColor": 4282601983,
        },
        "WFWorkflowImportQuestions": [],
        "WFWorkflowInputContentItemClasses": [
            "WFArticleContentItem",
            "WFRichTextContentItem",
            "WFStringContentItem",
            "WFURLContentItem",
        ],
        "WFWorkflowMinimumClientVersion": 900,
        "WFWorkflowMinimumClientVersionString": "900",
        "WFWorkflowNoInputBehavior": {
            "Name": "WFWorkflowNoInputBehaviorGetClipboard",
            "Parameters": {},
        },
        "WFWorkflowOutputContentItemClasses": [],
        "WFWorkflowTypes": [
            "ActionExtension",
            "NCWidget",
            "Watch",
        ],
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build unsigned RyoVideo.shortcut plist")
    parser.add_argument(
        "--output",
        default="RyoVideo_unsigned.shortcut",
        help="Đường dẫn file .shortcut đầu ra",
    )
    args = parser.parse_args()

    shortcut = build_ryo_video_shortcut()
    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "wb") as fp:
        plistlib.dump(shortcut, fp, fmt=plistlib.FMT_BINARY)
    print(f"Generated unsigned shortcut: {out_path} ({out_path.stat().st_size} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
