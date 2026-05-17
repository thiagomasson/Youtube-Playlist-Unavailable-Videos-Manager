import os
import io
import json
import textwrap
from pathlib import Path

import google_auth_oauthlib.flow
import googleapiclient.discovery
import googleapiclient.errors
from google.auth.transport.requests import Request as GoogleAuthRequest
from google.oauth2.credentials import Credentials

import PySimpleGUI as sg
from PIL import Image
import requests
import pyperclip


sg.theme("DarkGrey13")

APP_BACKGROUND = "#1f2329"
INPUT_BACKGROUND = "#2b313a"
BUTTON_BACKGROUND = "#3a4556"
TABLE_BACKGROUND = "#252a32"
TABLE_ALTERNATE_BACKGROUND = "#2d333d"
TABLE_TEXT = "#f2f4f8"
TABLE_HEADER_BACKGROUND = "#15191f"
TABLE_SELECTED_BACKGROUND = "#4f6fad"
TABLE_SELECTED_TEXT = "#ffffff"

sg.set_options(
    background_color=APP_BACKGROUND,
    element_background_color=APP_BACKGROUND,
    text_color=TABLE_TEXT,
    input_elements_background_color=INPUT_BACKGROUND,
    input_text_color=TABLE_TEXT,
    button_color=(TABLE_TEXT, BUTTON_BACKGROUND)
)


class Table(sg.Table):
    def _RightClickMenuCallback(self, event):
        self.user_event = event
        self.TKRightClickMenu.tk_popup(event.x_root, event.y_root, 0)
        self.TKRightClickMenu.grab_release()

    def position(self, event):
        region = self.Widget.identify('region', event.x, event.y)
        if region == 'heading':
            row = -1
        elif region == 'cell':
            row = int(self.Widget.identify_row(event.y)) - 1
        elif region == 'separator':
            row = None
        else:
            row = None
        col_identified = self.Widget.identify_column(event.x)
        if col_identified:
            column = int(self.Widget.identify_column(event.x)[1:]) - 1 - int(self.DisplayRowNumbers is True)
        else:
            column = None
        return row, column


scopes = ["https://www.googleapis.com/auth/youtube.force-ssl"]
working_directory = os.getcwd()
regions = ["AD", "AE", "AF", "AG", "AI", "AL", "AM", "AO", "AQ", "AR", "AS", "AT", "AU", "AW", "AX", "AZ", "BA",
           "BB", "BD", "BE", "BF", "BG", "BH", "BI", "BJ", "BL", "BM", "BN", "BO", "BQ", "BR", "BS", "BT", "BV",
           "BW", "BY", "BZ", "CA", "CC", "CD", "CF", "CG", "CH", "CI", "CK", "CL", "CM", "CN", "CO", "CR", "CU",
           "CV", "CW", "CX", "CY", "CZ", "DE", "DJ", "DK", "DM", "DO", "DZ", "EC", "EE", "EG", "EH", "ER", "ES",
           "ET", "FI", "FJ", "FK", "FM", "FO", "FR", "GA", "GB", "GD", "GE", "GF", "GG", "GH", "GI", "GL", "GM",
           "GN", "GP", "GQ", "GR", "GS", "GT", "GU", "GW", "GY", "HK", "HM", "HN", "HR", "HT", "HU", "ID", "IE",
           "IL", "IM", "IN", "IO", "IQ", "IR", "IS", "IT", "JE", "JM", "JO", "JP", "KE", "KG", "KH", "KI", "KM",
           "KN", "KP", "KR", "KW", "KY", "KZ", "LA", "LB", "LC", "LI", "LK", "LR", "LS", "LT", "LU", "LV", "LY",
           "MA", "MC", "MD", "ME", "MF", "MG", "MH", "MK", "ML", "MM", "MN", "MO", "MP", "MQ", "MR", "MS", "MT",
           "MU", "MV", "MW", "MX", "MY", "MZ", "NA", "NC", "NE", "NF", "NG", "NI", "NL", "NO", "NP", "NR", "NU",
           "NZ", "OM", "PA", "PE", "PF", "PG", "PH", "PK", "PL", "PM", "PN", "PR", "PS", "PT", "PW", "PY", "QA",
           "RE", "RO", "RS", "RU", "RW", "SA", "SB", "SC", "SD", "SE", "SG", "SH", "SI", "SJ", "SK", "SL", "SM",
           "SN", "SO", "SR", "SS", "ST", "SV", "SX", "SY", "SZ", "TC", "TD", "TF", "TG", "TH", "TJ", "TK", "TL",
           "TM", "TN", "TO", "TR", "TT", "TV", "TW", "TZ", "UA", "UG", "UM", "US", "UY", "UZ", "VA", "VC", "VE",
           "VG", "VI", "VN", "VU", "WF", "WS", "YE", "YT", "ZA", "ZM", "ZW"]


def get_app_state_dir():
    return Path(__file__).resolve().parent / "data"


app_state_dir = get_app_state_dir()
token_file = app_state_dir / "token.json"
settings_file = app_state_dir / "settings.json"


def load_settings():
    try:
        settings = json.loads(settings_file.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}
    return settings if isinstance(settings, dict) else {}


def save_settings(settings):
    app_state_dir.mkdir(parents=True, exist_ok=True)
    settings_file.write_text(json.dumps(settings, indent=2), encoding="utf-8")


def save_credentials(credentials):
    app_state_dir.mkdir(parents=True, exist_ok=True)
    token_file.write_text(credentials.to_json(), encoding="utf-8")


def load_saved_credentials():
    if not token_file.exists():
        return None

    try:
        credentials = Credentials.from_authorized_user_file(str(token_file), scopes)
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(GoogleAuthRequest())
            save_credentials(credentials)
    except Exception:
        return None

    return credentials if credentials and credentials.valid else None


def build_youtube_service(credentials):
    return googleapiclient.discovery.build("youtube", "v3", credentials=credentials)


def authenticate_with_client_secret(client_secrets_file):
    flow = google_auth_oauthlib.flow.InstalledAppFlow.from_client_secrets_file(
        client_secrets_file, scopes)
    credentials = flow.run_local_server(access_type="offline", prompt="consent")
    save_credentials(credentials)
    return credentials


def prompt_for_region(default_region=""):
    default_region = default_region if default_region in regions else ""
    layout = [[sg.Text("Select your region to check playlist availability.")],
              [sg.Combo(regions, default_value=default_region, size=(5, 7), key="-REGION-"),
               sg.Button("Continue")]]

    window = sg.Window("Choose region", layout, finalize=True)
    selected_region = None

    while True:
        event, values = window.read()
        if event == sg.WIN_CLOSED:
            break
        elif event == "Continue":
            region = str(values["-REGION-"]).upper()
            if region in regions:
                selected_region = region
                break
            sg.Popup("Please select a valid region", keep_on_top=True)

    window.close()
    return selected_region


def show_login_window(settings):
    default_region = str(settings.get("region", "")).upper()
    default_region = default_region if default_region in regions else ""
    default_client_secret = settings.get("client_secrets_file", "")
    if default_client_secret and not os.path.isfile(default_client_secret):
        default_client_secret = ""

    layout = [[sg.Text('Please authenticate. Browse to your client secret json file, select your region then click login')],
              [sg.InputText(default_client_secret, key="-FILE_PATH-"),
               sg.FileBrowse(initial_folder=working_directory, file_types=(("JSON Files", "*.json"),),
                             key="-BROWSE-")],
              [sg.Combo(regions, default_value=default_region, size=(5, 7), key="-REGION-"),
               sg.Button('Click here to Login')]]

    window = sg.Window('YT API Auth', layout, finalize=True)
    credentials = None
    selected_region = None

    while True:
        event, values = window.read()
        if event == sg.WIN_CLOSED:
            break
        elif event == 'Click here to Login':
            client_secrets_file = values["-FILE_PATH-"]
            if client_secrets_file == "":
                sg.Popup('Browse to your secret json file first before logging in', keep_on_top=True)
                continue
            elif not os.path.isfile(client_secrets_file):
                sg.Popup('The selected secret json file does not exist', keep_on_top=True)
                continue
            elif str(values["-REGION-"]).upper() in regions:
                selected_region = str(values["-REGION-"]).upper()
                os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "0"

                try:
                    credentials = authenticate_with_client_secret(client_secrets_file)
                except Exception as exc:
                    sg.Popup(f"Login failed: {exc}", keep_on_top=True)
                    credentials = None
                    selected_region = None
                    continue

                settings["client_secrets_file"] = client_secrets_file
                settings["region"] = selected_region
                save_settings(settings)
                break
            else:
                sg.Popup("Please select a valid region", keep_on_top=True)

    window.close()
    return credentials, selected_region


def get_playlist_window_size():
    try:
        screen_width, screen_height = sg.Window.get_screen_size()
    except Exception:
        return 1200, 800

    width = max(900, int(screen_width * 0.85))
    height = max(650, int(screen_height * 0.85))
    return width, height


def is_video_unavailable(youtube, selected_region, video_id, video_availability_cache):
    cache_key = (selected_region, video_id)
    if cache_key in video_availability_cache:
        return video_availability_cache[cache_key]

    request = youtube.videos().list(
        part="contentDetails",
        id=video_id
    )
    res = request.execute()
    unavailable = False

    if res["pageInfo"]["totalResults"] == 0:
        unavailable = True
    elif res["pageInfo"]["totalResults"] > 0:
        region_restriction = res["items"][0]["contentDetails"].get("regionRestriction", {})
        if selected_region in region_restriction.get("blocked", []):
            unavailable = True
        elif "allowed" in region_restriction and selected_region not in region_restriction["allowed"]:
            unavailable = True

    video_availability_cache[cache_key] = unavailable
    return unavailable


def show_unavailable_videos_popup(youtube, selected_region, playlist_id, playlist_count, playlist_name,
                                  video_availability_cache):
    layout = [[sg.Text("Checking the videos in the playlist. Please wait")],
              [sg.ProgressBar(playlist_count, orientation='h', size=(50, 20), border_width=4, key='-PROGRESS_BAR-',
                              bar_color=("deep sky blue", "snow"))],
              [sg.Text("0/" + str(playlist_count), key='-PROGRESS_TEXT-')],
              [sg.Button("Cancel", key="-CANCEL_LOADING-")]
              ]

    loading_window = sg.Window("Loading", layout, resizable=True, finalize=True, keep_on_top=True)
    loading_window.bring_to_front()
    loading_progress = 0

    request = youtube.playlistItems().list(
        part="snippet",
        maxResults=50,
        playlistId=playlist_id
    )
    selected_playlist = request.execute()
    cont = True
    nextToken = ""
    data = []

    def loading_cancelled():
        event, _ = loading_window.read(timeout=0)
        return event == sg.WIN_CLOSED or event == "-CANCEL_LOADING-"

    while cont:
        if loading_cancelled():
            loading_window.close()
            return

        if "nextPageToken" in selected_playlist:
            nextToken = selected_playlist["nextPageToken"]
        else:
            cont = False

        for sp_item in selected_playlist["items"]:
            if loading_cancelled():
                loading_window.close()
                return

            loading_progress += 1
            loading_window['-PROGRESS_BAR-'].update(loading_progress)
            loading_window['-PROGRESS_TEXT-'].update(str(loading_progress) + "/" + str(playlist_count))
            playlist_index = sp_item["snippet"].get("position", loading_progress - 1) + 1
            video_id = sp_item["snippet"]["resourceId"]["videoId"]

            if is_video_unavailable(youtube, selected_region, video_id, video_availability_cache):
                if loading_cancelled():
                    loading_window.close()
                    return

                data.append([playlist_index, sp_item["snippet"]["title"],
                             "https://www.youtube.com/watch?v=" + str(video_id), sp_item["id"], ""])

        if loading_cancelled():
            loading_window.close()
            return

        if not cont:
            break

        request = youtube.playlistItems().list(
            part="snippet",
            maxResults=50,
            pageToken=nextToken,
            playlistId=playlist_id
        )
        selected_playlist = request.execute()

    loading_window.close()

    headings = ["#", "Title", "Link", "ID in playlist", "Status"]
    right_click_menu = ['&Right', ['Copy']]

    layout = [
        [Table(data, headings=headings, expand_x=True, expand_y=True, enable_events=True, auto_size_columns=True,
               background_color=TABLE_BACKGROUND, alternating_row_color=TABLE_ALTERNATE_BACKGROUND,
               text_color=TABLE_TEXT, header_background_color=TABLE_HEADER_BACKGROUND,
               header_text_color=TABLE_TEXT, selected_row_colors=(TABLE_SELECTED_TEXT, TABLE_SELECTED_BACKGROUND),
               justification='center', right_click_menu=right_click_menu, key='-TABLE-')],
        [sg.Button(f"Remove video from {playlist_name}", key="del"),
         sg.Text("", key="-REMOVE_STATUS-", size=(40, 1)),
         sg.Text("You can right click any field to copy the text")]
    ]
    results_window = sg.Window(f"Unavailable videos in {playlist_name}", layout, finalize=True, resizable=True,
                               size=(1300, 650), keep_on_top=True)
    results_window.bring_to_front()
    table = results_window["-TABLE-"]

    while True:
        event, values = results_window.read()
        if event == "Exit" or event == sg.WIN_CLOSED:
            break
        elif event == "Copy":
            e = table.user_event
            row, col = position = table.position(e)
            if None not in position and row >= 0:
                text = data[row][col]
                print(text)
                pyperclip.copy(text)
        elif event == "del":
            selected_rows = values.get("-TABLE-", [])
            if not selected_rows:
                results_window["-REMOVE_STATUS-"].update("Select a video first.")
                continue

            row = selected_rows[0]
            playlist_item_id = data[row][3]
            if data[row][4] == "Removed":
                results_window["-REMOVE_STATUS-"].update("That video was already removed.")
                continue

            results_window["-REMOVE_STATUS-"].update("Removing...")
            try:
                request = youtube.playlistItems().delete(
                    id=playlist_item_id
                )
                request.execute()
            except googleapiclient.errors.HttpError as exc:
                data[row][4] = "Failed"
                results_window["-REMOVE_STATUS-"].update(f"Remove failed: {exc.reason}")
            except Exception as exc:
                data[row][4] = "Failed"
                results_window["-REMOVE_STATUS-"].update(f"Remove failed: {exc}")
            else:
                data[row][4] = "Removed"
                results_window["-REMOVE_STATUS-"].update("Removed.")

            table.update(values=data)
    results_window.close()


def main():
    settings = load_settings()
    credentials = load_saved_credentials()
    selected_region = str(settings.get("region", "")).upper()

    if credentials and selected_region not in regions:
        selected_region = prompt_for_region(selected_region)
        if not selected_region:
            return
        settings["region"] = selected_region
        save_settings(settings)

    if not credentials:
        credentials, selected_region = show_login_window(settings)
        if not credentials or not selected_region:
            return

    youtube = build_youtube_service(credentials)

    request = youtube.playlists().list(
        part="snippet,contentDetails",
        maxResults=200,
        mine=True
    )
    pl_list = request.execute()
    pl_items = pl_list["items"]

    playlist_window_width, playlist_window_height = get_playlist_window_size()
    playlist_card_width = 360
    playlists_per_row = max(1, (playlist_window_width - 60) // playlist_card_width)
    playlist_cards = []
    playlist_keys = set()
    playlist_info = {}
    video_availability_cache = {}

    num = 0
    for item in pl_items:
        respo = requests.get(item["snippet"]["thumbnails"]["medium"]["url"])
        pil_image = Image.open(io.BytesIO(respo.content))
        png_bio = io.BytesIO()
        pil_image.save(png_bio, format="PNG")
        png_data = png_bio.getvalue()
        title = str(item["snippet"]["title"])
        button_title = textwrap.shorten(title, width=70, placeholder="...")
        playlist_key = item["id"] + " " + str(item["contentDetails"]["itemCount"])
        playlist_keys.add(playlist_key)
        playlist_info[playlist_key] = {
            "id": item["id"],
            "count": int(item["contentDetails"]["itemCount"]),
            "name": title
        }

        playlist_cards.append(
            sg.Column(
                [[sg.Image(data=png_data, key=f"-PL-IMG-{num}-")],
                 [sg.Button(button_title,
                            key=playlist_key,
                            tooltip=title,
                            size=(36, 2),
                            auto_size_button=False)]],
                element_justification='c',
                vertical_alignment='top',
                pad=(8, 8),
                size=(playlist_card_width, 245)
            )
        )
        num += 1

    playlist_grid = [
        playlist_cards[index:index + playlists_per_row]
        for index in range(0, len(playlist_cards), playlists_per_row)
    ]

    layout = [
        [
            sg.Column(playlist_grid, scrollable=True, vertical_scroll_only=True,
                      expand_x=True, expand_y=True,
                      size=(playlist_window_width - 25, playlist_window_height - 25),
                      key="-PLAYLIST_GRID-")
        ]
    ]
    
    window = sg.Window('Choose a playlist', layout, resizable=True, finalize=True,
                       size=(playlist_window_width, playlist_window_height))
    window.bring_to_front()
    while True:
        event, values = window.read()
        if event == "Exit" or event == sg.WIN_CLOSED:
            break
        elif event in playlist_keys:
            selected_playlist = playlist_info[event]
            show_unavailable_videos_popup(
                youtube, selected_region, selected_playlist["id"], selected_playlist["count"], selected_playlist["name"],
                video_availability_cache)
            window.bring_to_front()
    window.close()


if __name__ == "__main__":
    main()
