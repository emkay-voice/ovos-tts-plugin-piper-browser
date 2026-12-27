# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-tts-plugin-piper-browser/main/icon.png' card_color='#000000' width='50' height='50' style='vertical-align:bottom'/> ovos-tts-plugin-piper-browser

An [OpenVoiceOS](https://openvoiceos.org) text-to-speech plugin that makes
**Piper** voices on the device itself, in the browser, as WebAssembly. After
the voice has been downloaded once, nothing leaves the device to speak.

It was made for [Emkay](https://github.com/emkay-voice/emkay), OpenVoiceOS in
the browser (Pyodide), and is Emkay's stand-in for
[ovos-tts-plugin-piper](https://github.com/OpenVoiceOS/ovos-tts-plugin-piper),
which needs onnxruntime and espeak-ng and so cannot be installed in a browser.

## How it works

The plugin gives the sentence to the host page's Piper engine and gets a WAV
back. In Emkay that is [`web/piper.js`](https://github.com/emkay-voice/emkay/blob/main/web/piper.js),
in the same Web Worker as OVOS:

- piper-phonemize (espeak-ng) as WebAssembly
  ([@diffusionstudio/piper-wasm](https://www.npmjs.com/package/@diffusionstudio/piper-wasm))
- the voice model on onnxruntime-web
- the voice itself from rhasspy's [piper-voices](https://huggingface.co/rhasspy/piper-voices),
  downloaded the first time and kept in the browser's cache

Until the voice is ready, the plugin raises, and the host speaks with
`tts.fallback_module` instead (Emkay does), so OVOS is never silent while a
voice downloads: about 63 MB, plus 18 MB of espeak-ng data the first time.

A host provides, as a global the worker's Python can reach (`js`):

```js
globalThis.emkayPiper = {
  ready: async (voice) => true | false,   // false: starts the download
  synth: async (text, voice, speaker, speed) => Uint8Array,   // a WAV; speed 1 is normal
};
```

It is called through JSPI (`pyodide.ffi.run_sync`), so the host must run
OVOS where Python can wait for JavaScript.

## Config

`voice` is a piper-voices name. Without one, the plugin takes the voice for
OVOS' language: English (US and GB), Danish, German, Spanish, French, Italian,
Dutch, Portuguese (Portugal and Brazil), Catalan, Basque, Swedish and Norwegian
Bokmål. English is
`en_GB-alan-low`, Alan - the voice OpenVoiceOS speaks with by default, and
Mycroft's before it.

The chosen `voice` (and its `speaker`) speaks **its own language only**. A
sentence in another language - a `speak` message with another `lang`, such as
the English word in the language teacher's "Hvad betyder *dog*?" - gets that
language's voice from the list above, so the Danish voice doesn't read
English words.

The first time, the voice downloads (tens of MB) and the plugin fails that
sentence so `fallback_module` says it. With `"wait_for_download": true` it
waits for the voice instead; for when there is no network to fall back on
(Emkay's "local only" mode sets it).

**Slower or faster.** `"speed"` (default 1.0) sets the voice's speed – 0.8 is a
little slower. A sentence can ask for it too, with SSML:
`<speak><prosody rate="slow">Once upon a time</prosody></speak>` (`x-slow`,
`slow`, `medium`, `fast`, `x-fast` or a percentage, like `80%`) – Emkay
Blocks' *say … slowly* does that. The plugin keeps `speak` and `prosody`
(`ssml_tags`), says the sentence without the markup and passes the speed on;
OpenVoiceOS takes the tags away for a voice that doesn't read them.

In the [control panel](https://github.com/OpenVoiceOS/ovos-control-panel) the plugin has a page under Voice: the voice, the speaker and
`wait_for_download`, saved in the section above, and whether it is the voice
in use, with a sentence to hear it (`controlpanel.json`).

## Without the control panel

The settings are in `~/.config/mycroft/mycroft.conf`, under `tts` → `ovos-tts-plugin-piper-browser`:

| Setting | Default | What it does |
|---|---|---|
| `voice` | not set | A piper-voices name. Not set: the one for OVOS' language, above |
| `speaker` | `0` | Which speaker, for a voice with more than one |
| `speed` | `1.0` | The voice's speed; `0.8` is a little slower |
| `wait_for_download` | `false` | Wait for the voice the first time, instead of letting `fallback_module` say it |

For example, a Danish voice that speaks a little slower:

```json
{
  "tts": {
    "module": "ovos-tts-plugin-piper-browser",
    "fallback_module": "ovos-tts-plugin-server",
    "ovos-tts-plugin-piper-browser": {
      "voice": "da_DK-talesyntese-medium",
      "speed": 0.9
    }
  }
}
```

`module` is what makes OpenVoiceOS use the plugin. If `mycroft.conf` already has a `tts` part,
change it there. Restart OpenVoiceOS afterwards.

## Questions and ideas

Ask, share an idea or show what you made in [Plugins & Voices](https://github.com/orgs/emkay-voice/discussions/categories/plugins-voices) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-tts-plugin-piper-browser/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.

espeak-ng, inside piper-wasm, is GPL-3.0.

### The voices

The voices aren't part of this package. They are downloaded from [piper-voices](https://huggingface.co/rhasspy/piper-voices), and each
has a licence of its own, in its model card. These are the ones used when you haven't chosen another:

| Language | Voice | Licence |
|---|---|---|
| English | [Alan](https://huggingface.co/rhasspy/piper-voices/blob/main/en/en_GB/alan/low/MODEL_CARD) (Alan Pope, the voice of Mycroft) | **© 2022 Mycroft AI, all rights reserved. Not licensed for commercial use** |
| Danish | [talesyntese](https://huggingface.co/rhasspy/piper-voices/blob/main/da/da_DK/talesyntese/medium/MODEL_CARD) | CC0 |
| German | [Thorsten](https://huggingface.co/rhasspy/piper-voices/blob/main/de/de_DE/thorsten/medium/MODEL_CARD) | CC0 |
| Spanish | [davefx](https://huggingface.co/rhasspy/piper-voices/blob/main/es/es_ES/davefx/medium/MODEL_CARD) | CC0 |
| French | [siwis](https://huggingface.co/rhasspy/piper-voices/blob/main/fr/fr_FR/siwis/medium/MODEL_CARD) ([SIWIS dataset](https://datashare.is.ed.ac.uk/handle/10283/2353)) | CC BY 4.0 |
| Italian | [paola](https://huggingface.co/rhasspy/piper-voices/blob/main/it/it_IT/paola/medium/MODEL_CARD) | CC0 |
| Dutch | [pim](https://huggingface.co/rhasspy/piper-voices/blob/main/nl/nl_NL/pim/medium/MODEL_CARD) | CC0 |
| Portuguese (Portugal) | [tugão](https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_PT/tug%C3%A3o/medium/MODEL_CARD) | CC0 |
| Portuguese (Brazil) | [faber](https://huggingface.co/rhasspy/piper-voices/blob/main/pt/pt_BR/faber/medium/MODEL_CARD) | CC0 |
| Catalan | [upc_ona](https://huggingface.co/rhasspy/piper-voices/blob/main/ca/ca_ES/upc_ona/medium/MODEL_CARD) ([FestCat, UPC](https://collectivat.cat/asr#upc-festcat-tts-corpora)) | CC BY-SA 3.0 ES |
| Basque | [antton](https://huggingface.co/rhasspy/piper-voices/blob/main/eu/eu_ES/antton/medium/MODEL_CARD) ([Itzune](https://huggingface.co/datasets/itzune/antton-dataset)) | CC BY 4.0 |
| Swedish | [nst](https://huggingface.co/rhasspy/piper-voices/blob/main/sv/sv_SE/nst/medium/MODEL_CARD) | CC0 |
| Norwegian | [talesyntese](https://huggingface.co/rhasspy/piper-voices/blob/main/no/no_NO/talesyntese/medium/MODEL_CARD) | CC0 |

**Alan is not for commercial use.** He is the default because he is OpenVoiceOS' voice, and was Mycroft's before that. If you build
something you sell, choose another English voice, such as `en_GB-cori-medium` (CC BY 4.0) or `en_US-ljspeech-medium` (public domain).
