#!/usr/bin/env python3
"""
Sinh file Apple Shortcut unsigned (binary plist) cho Ryo Video.
File output sau đó được ký số trên macOS (GitHub Actions macos-latest) bằng:
    shortcuts sign --mode anyone --input RyoVideo_unsigned.shortcut --output RyoVideo.shortcut

Repo: https://github.com/thanhpk6120/ryo_video
"""

from __future__ import annotations

import argparse
import plistlib
import uuid
from pathlib import Path
from typing import Any, Dict, List, Tuple


OBJ_REPLACE = "\uFFFC"


def new_uuid() -> str:
    return str(uuid.uuid4()).upper()


def var_ref(name: str, aggrandizements: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    val: Dict[str, Any] = {
        "Type": "Variable",
        "VariableName": name,
    }
    if aggrandizements:
        val["Aggrandizements"] = aggrandizements
    return {"Value": val, "WFSerializationType": "WFTextTokenAttachment"}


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
    Tạo WFTextTokenString từ danh sách trộn lẫn chuỗi thường và attachment dict
    (attachment là phần 'Value' của var_ref / output_ref / repeat_item_ref).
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


def dict_text_item(key: str, value: str) -> Dict[str, Any]:
    return {
        "WFItemType": 0,  # Text
        "WFKey": {
            "Value": {"string": key, "attachmentsByRange": {}},
            "WFSerializationType": "WFTextTokenString",
        },
        "WFValue": {
            "Value": {"string": value, "attachmentsByRange": {}},
            "WFSerializationType": "WFTextTokenString",
        },
    }


def build_ryo_video_shortcut() -> Dict[str, Any]:
    actions: List[Dict[str, Any]] = []

    # 1. Dictionary (6 chế độ)
    uuid_dict = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.dictionary",
            "WFWorkflowActionParameters": {
                "UUID": uuid_dict,
                "WFItems": {
                    "Value": {
                        "WFDictionaryFieldValueItems": [
                            dict_text_item("Video tốt nhất (Best)", "best"),
                            dict_text_item("Video 1080p", "1080"),
                            dict_text_item("Video 720p", "720"),
                            dict_text_item("Album / Ảnh (Slideshow)", "album"),
                            dict_text_item("Chỉ tải Nhạc (MP3)", "audio"),
                            dict_text_item("Cập nhật ngay (Update)", "update"),
                        ]
                    },
                    "WFSerializationType": "WFDictionaryFieldValue",
                },
            },
        }
    )

    # 2. Choose from List -> Set Variable Mode
    uuid_choose = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.choosefromlist",
            "WFWorkflowActionParameters": {
                "UUID": uuid_choose,
                "WFInput": output_ref(uuid_dict, "Dictionary"),
                "WFChooseFromListActionPrompt": "Ryo Video — Chọn chế độ:",
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.setvariable",
            "WFWorkflowActionParameters": {
                "WFVariableName": "Mode",
                "WFInput": output_ref(uuid_choose, "Chosen Item"),
            },
        }
    )

    # 3. If Mode is not "update" -> Get URL -> Validate -> Text -> Base64 Encode (None) -> Set UrlB64
    grp_not_update = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_not_update,
                "WFControlFlowMode": 0,
                "WFCondition": 5,  # is not
                "WFConditionalActionString": "update",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": var_ref("Mode", as_text_aggrandizement()),
                },
            },
        }
    )

    uuid_urls = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.detect.link",
            "WFWorkflowActionParameters": {
                "UUID": uuid_urls,
                "WFInput": shortcut_input_ref(),
            },
        }
    )

    uuid_first_url = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.getitemfromlist",
            "WFWorkflowActionParameters": {
                "UUID": uuid_first_url,
                "WFInput": output_ref(uuid_urls, "URLs"),
                "WFItemSpecifier": "First Item",
            },
        }
    )

    # Nested If: URL does not have any value -> Alert + Stop
    grp_no_url = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_no_url,
                "WFControlFlowMode": 0,
                "WFCondition": 101,  # does not have any value
                "WFInput": {
                    "Type": "Variable",
                    "Variable": output_ref(uuid_first_url, "Item from List"),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.alert",
            "WFWorkflowActionParameters": {
                "WFAlertActionTitle": "Ryo Video",
                "WFAlertActionMessage": "Không tìm thấy đường link hợp lệ.",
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
                "GroupingIdentifier": grp_no_url,
                "WFControlFlowMode": 2,
            },
        }
    )

    # Wrap URL in Text so Base64 Encode encodes the URL string, not fetched HTML
    uuid_url_text = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.gettext",
            "WFWorkflowActionParameters": {
                "UUID": uuid_url_text,
                "WFTextActionText": token_string(
                    [output_ref(uuid_first_url, "Item from List")["Value"]]
                ),
            },
        }
    )

    uuid_b64 = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.base64encode",
            "WFWorkflowActionParameters": {
                "UUID": uuid_b64,
                "WFInput": output_ref(uuid_url_text, "Text"),
                "WFBase64LineBreakMode": "None",
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.setvariable",
            "WFWorkflowActionParameters": {
                "WFVariableName": "UrlB64",
                "WFInput": output_ref(uuid_b64, "Base64 Encoded"),
            },
        }
    )

    # End If Mode is not update
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_not_update,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 4. a-Shell Execute Command (POSIX sh -c atomic bootstrap + run, then open shortcuts://)
    shell_prefix = (
        "sh -c '"
        'R="${SHORTCUTS:-$HOME/Documents}/ryo_video_result.txt"; '
        'F="$HOME/Documents/ryo_video/ryo_video.py"; '
        'rm -f "$R"; '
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
    shell_suffix = "\"' ; open shortcuts://"

    cmd_token = token_string(
        [
            shell_prefix,
            var_ref("Mode", as_text_aggrandizement())["Value"],
            shell_mid,
            var_ref("UrlB64", as_text_aggrandizement())["Value"],
            shell_suffix,
        ]
    )

    actions.append(
        {
            "WFWorkflowActionIdentifier": "AsheKube.app.a-Shell.ExecuteCommandIntent",
            "WFWorkflowActionParameters": {
                "ShowWhenRun": False,
                "keepGoing": True,
                "openWindow": "open",  # Enum value: open (yes / Always)
                "command": [cmd_token],
            },
        }
    )

    # 5. Wait to Return
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.waittoreturn",
            "WFWorkflowActionParameters": {},
        }
    )

    # 6. a-Shell Get File (ryo_video_result.txt) -> Get Text -> Set Variable Result
    uuid_res_file = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "AsheKube.app.a-Shell.GetFileIntent",
            "WFWorkflowActionParameters": {
                "UUID": uuid_res_file,
                "ShowWhenRun": False,
                "errorIfNotFound": False,
                "fileName": "ryo_video_result.txt",
            },
        }
    )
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
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.setvariable",
            "WFWorkflowActionParameters": {
                "WFVariableName": "Result",
                "WFInput": output_ref(uuid_res_text, "Text"),
            },
        }
    )

    # 7. If Result does not have any value -> Alert + Stop
    grp_empty_res = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_empty_res,
                "WFControlFlowMode": 0,
                "WFCondition": 101,
                "WFInput": {
                    "Type": "Variable",
                    "Variable": var_ref("Result", as_text_aggrandizement()),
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
                "GroupingIdentifier": grp_empty_res,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 8. If Result begins with "ERROR:" -> Alert + Stop
    grp_err_res = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_err_res,
                "WFControlFlowMode": 0,
                "WFCondition": 8,  # begins with
                "WFConditionalActionString": "ERROR:",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": var_ref("Result", as_text_aggrandizement()),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.alert",
            "WFWorkflowActionParameters": {
                "WFAlertActionTitle": "Tải thất bại",
                "WFAlertActionMessage": token_string(
                    [var_ref("Result", as_text_aggrandizement())["Value"]]
                ),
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
                "GroupingIdentifier": grp_err_res,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 9. If Result begins with "OK:" -> Alert + Stop (update mode)
    grp_ok_res = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_ok_res,
                "WFControlFlowMode": 0,
                "WFCondition": 8,  # begins with
                "WFConditionalActionString": "OK:",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": var_ref("Result", as_text_aggrandizement()),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.alert",
            "WFWorkflowActionParameters": {
                "WFAlertActionTitle": "Ryo Video",
                "WFAlertActionMessage": token_string(
                    [var_ref("Result", as_text_aggrandizement())["Value"]]
                ),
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
                "GroupingIdentifier": grp_ok_res,
                "WFControlFlowMode": 2,
            },
        }
    )

    # 10. Split Text by New Lines
    uuid_split = new_uuid()
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.text.split",
            "WFWorkflowActionParameters": {
                "UUID": uuid_split,
                "text": var_ref("Result", as_text_aggrandizement()),
                "WFTextSeparator": "New Lines",
            },
        }
    )

    # 11. Repeat with Each -> Get File -> Save File (audio) / Save to Photo Album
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
                "WFCondition": 100,  # has any value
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
                "errorIfNotFound": False,
                "fileName": token_string([repeat_item_ref()["Value"]]),
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.setvariable",
            "WFWorkflowActionParameters": {
                "WFVariableName": "MediaFile",
                "WFInput": output_ref(uuid_media_file, "File"),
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
                "WFCondition": 4,  # is
                "WFConditionalActionString": "audio",
                "WFInput": {
                    "Type": "Variable",
                    "Variable": var_ref("Mode", as_text_aggrandizement()),
                },
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.documentpicker.save",
            "WFWorkflowActionParameters": {
                "WFInput": var_ref("MediaFile"),
                "WFAskWhereToSave": True,
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.conditional",
            "WFWorkflowActionParameters": {
                "GroupingIdentifier": grp_is_audio,
                "WFControlFlowMode": 1,  # Otherwise
            },
        }
    )
    actions.append(
        {
            "WFWorkflowActionIdentifier": "is.workflow.actions.savetocameraroll",
            "WFWorkflowActionParameters": {
                "WFInput": var_ref("MediaFile"),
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

    # 12. Show Notification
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
            "WFWorkflowIconGlyphNumber": 59761,  # download icon
            "WFWorkflowIconStartColor": 4282601983,  # blue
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
