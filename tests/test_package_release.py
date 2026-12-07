#!/usr/bin/env python3

from __future__ import annotations

import contextlib
import hashlib
import importlib.machinery
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from shinigami_suite.config import remove_suite  # noqa: E402
from shinigami_suite.model import Suite  # noqa: E402


NAYUKI_NOTICE = """Third-party notice: QR Code generator library

Copyright (c) Project Nayuki. (MIT License)
https://www.nayuki.io/page/qr-code-generator-library

Permission is hereby granted, free of charge, to any person obtaining a copy of
this software and associated documentation files (the "Software"), to deal in
the Software without restriction, including without limitation the rights to
use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of
the Software, and to permit persons to whom the Software is furnished to do so,
subject to the following conditions:
- The above copyright notice and this permission notice shall be included in
  all copies or substantial portions of the Software.
- The Software is provided "as is", without warranty of any kind, express or
  implied, including but not limited to the warranties of merchantability,
  fitness for a particular purpose and noninfringement. In no event shall the
  authors or copyright holders be liable for any claim, damages or other
  liability, whether in an action of contract, tort or otherwise, arising from,
  out of or in connection with the Software or the use or other dealings in the
  Software."""


def has_complete_nayuki_notice(text: str) -> bool:
    marker = "Third-party notice: QR Code generator library"
    return marker in text and text.split(marker, 1)[1].strip() == (
        NAYUKI_NOTICE.split(marker, 1)[1].strip()
    )


class PackageReleaseTests(unittest.TestCase):
    def test_nayuki_notice_is_complete_and_truncation_fails(self) -> None:
        license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")
        self.assertTrue(has_complete_nayuki_notice(license_text))
        truncated = license_text.split(
            "Permission is hereby granted", 1
        )[0].rstrip()
        self.assertFalse(has_complete_nayuki_notice(truncated))

    def test_versions_and_all_plugin_manifests_agree(self) -> None:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        suite = json.loads(
            (ROOT / "contracts/plugin-suite-v1.json").read_text(encoding="utf-8")
        )
        marker = json.loads(
            (ROOT / "packaging/package-metadata.json").read_text(encoding="utf-8")
        )
        self.assertEqual(suite["suiteVersion"], version)
        self.assertEqual(marker["version"], version)
        runtime = (
            ROOT / "shinigami.state/runtime/Runtime.qml"
        ).read_text(encoding="utf-8")
        self.assertIn(f'suiteVersion: "{version}"', runtime)
        for plugin in suite["plugins"]:
            manifest = json.loads(
                (ROOT / plugin["id"] / "manifest.json").read_text(encoding="utf-8")
            )
            self.assertEqual(manifest["version"], version, plugin["id"])
            for source in (ROOT / plugin["id"]).rglob("*.qml"):
                text = source.read_text(encoding="utf-8")
                for implementation_version in re.findall(
                    r'implementationVersion:\s*"([^"]+)"', text
                ):
                    self.assertEqual(
                        implementation_version, version, str(source.relative_to(ROOT))
                    )

    def test_user_visible_plugin_count_matches_suite_contract(self) -> None:
        suite = json.loads(
            (ROOT / "contracts/plugin-suite-v1.json").read_text(encoding="utf-8")
        )
        preview = (
            ROOT
            / "shinigami.control-center"
            / "SemanticPreviewImage.qml"
        ).read_text(encoding="utf-8")
        count = len(suite["plugins"])
        self.assertIn(f'value: "{count} / {count}"', preview)

    def test_lifecycle_contract_pins_exact_release_identities(self) -> None:
        contract = json.loads(
            (ROOT / "contracts/lifecycle-predecessors-v1.json").read_text(
                encoding="utf-8"
            )
        )
        states = {item["id"]: item for item in contract["states"]}
        expected = {
            "public-beta.11": {
                "suiteVersion": "0.1.1-beta.11",
                "sourceRevisions": [
                    "adbb11068e9c77561ff0c3d1b8fca5212653ae3c",
                    "package:0.1.1-beta.11",
                ],
                "settingsStorageVersion": 0,
                "payloadDigest": "27f092d27e772bb33ccddc79de28079759c3f666f293c346e6a974039529c032",
            },
            "step-5-tip": {
                "suiteVersion": "0.1.1-beta.11",
                "sourceRevisions": [
                    "5154c020a44d71139a6614a183ec91021b9772c1"
                ],
                "settingsStorageVersion": 0,
                "payloadDigest": "418544f59ac78c6dce84badf99c19931c586c2b441eb484a44b57556c8295226",
            },
            "public-beta.12": {
                "suiteVersion": "0.1.1-beta.12",
                "sourceRevisions": [
                    "3c6d0696f98f2953b2d7b434e3c0728bd6f86369"
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "3c5c59b359b2ef6afad7e8c898682e20b38c940ab7479bb04ca164d13cabbc6f",
            },
            "public-beta.13": {
                "suiteVersion": "0.1.1-beta.13",
                "sourceRevisions": [
                    "2760cdb8272255790d5e4613fed8a48cb63c3555",
                    "3cb7f6d26df47b0e2d697575e4b42ba48e405c1d",
                    "package:0.1.1-beta.13",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "84f25408c8068c839884415a0a48c85922f54e22c782a6b19791e07903278c69",
            },
            "source-beta.14": {
                "suiteVersion": "0.1.1-beta.14",
                "sourceRevisions": [
                    "11c9f63147ffea3265bdff442bb556f23700d209",
                    "36ceb7ddcd58eb3a7d78485db3f0be53840e12e6",
                    "513b7ec4d05e9633070e10f7b42ea2335ee448e8",
                    "32a0044656d7c4910f3e424fdca7e5597c112066",
                    "87eb87d508e9f0dd5d6c46ce076fac1b05e1507e",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "70a76ad6ba877381a2663c1ac76b6eaf7883bb724dfa0d2c017e113ec1946577",
            },
            "public-beta.14.1": {
                "suiteVersion": "0.1.1-beta.14.1",
                "sourceRevisions": [
                    "7a6c853b1947d303bad9a5b640c224c01b669106",
                    "b9bf65993bc04c1d49dc98a78b60d5594478a7bd",
                    "package:0.1.1-beta.14.1",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "0350a8f66d81dc640b6d268ace149620ae78c40aea13ad2cd507ad6de93d8de3",
            },
            "public-beta.15": {
                "suiteVersion": "0.1.1-beta.15",
                "sourceRevisions": [
                    "4e91c26ebf4da07476d4be6176f29d7662fed9c1",
                    "91b2cd0f886c15962a2627aea3269f4c09cae828",
                    "7c0499289c48b9f4b3dfd28687a23824e752f15d",
                    "package:0.1.1-beta.15",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "7eeb2a88e0920d2fe647f4ef88b8a00ad54a205c3b627234b402d50b4709b11d",
            },
            "public-beta.15.1": {
                "suiteVersion": "0.1.1-beta.15.1",
                "sourceRevisions": [
                    "36e4b9f0de428c17248d40592461a9e3f3f750f8",
                    "533110d7abda296b56369f304a618f9313e1f12f",
                    "package:0.1.1-beta.15.1",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "31a2e133191264e2e63919eed7f43c5393ac5c5aadda23ea9199afd211f53274",
            },
            "public-beta.15.2": {
                "suiteVersion": "0.1.1-beta.15.2",
                "sourceRevisions": [
                    "c45af77c8333b691ac36522247b6e5b5481a3666",
                    "aaf7611d66ed5f99078fc5419bc3ba4db6164bed",
                    "package:0.1.1-beta.15.2",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "5401b03f80a876f636d2635478cbe5af3da75c49022a614823a5c6586a3170d0",
            },
            "public-beta.15.3": {
                "suiteVersion": "0.1.1-beta.15.3",
                "sourceRevisions": [
                    "5b1d21f0cea73bb9e7997278a828b3ef295e6c94",
                    "db579163a4b1004a7cc09ee565cac616db9ff627",
                    "package:0.1.1-beta.15.3",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "60e1904b23e98317e896fdd0bbf98daf44ba504f5eb22f3a8ae86ab5ab72a342",
            },
            "public-beta.15.4": {
                "suiteVersion": "0.1.1-beta.15.4",
                "sourceRevisions": [
                    "6594b989c9f5edfe557669b0413a9bd3e50f8e81",
                    "67d87c5d7f61fca4b05e79a089238805e0e0737f",
                    "81f6bcd28cf0e0b5c435761150b2b73083f1e4fa",
                    "package:0.1.1-beta.15.4",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "5686a127809125ea0b715f41fd4cf9d9bc6817b372ce8b0370dcb42337a616fa",
            },
            "public-beta.16": {
                "suiteVersion": "0.1.1-beta.16",
                "sourceRevisions": [
                    "4840482ec0e06a2ebd478120833d4fae1f30889e",
                    "05548c8d9ffdf0d37962d6e423e2a0dc21b8cd91",
                    "package:0.1.1-beta.16",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "f08b4ec613f248fda62d7dec9865ea46a846fa2e91b2723a186adc0ab0bffc41",
            },
            "public-beta.16.1": {
                "suiteVersion": "0.1.1-beta.16.1",
                "sourceRevisions": [
                    "3b35049af69aba57784376e916f50146d61eb411",
                    "65c8d8bf72a674a35c5bb8ae85d0fff21b4e5cb6",
                    "package:0.1.1-beta.16.1",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "46f72fd02b00dbe34326dbbdf6e95556e7e35641a4d597c5281bc2beed94a974",
            },
            "public-beta.16.2": {
                "suiteVersion": "0.1.1-beta.16.2",
                "sourceRevisions": [
                    "bd1224ba92fbf279666abe362ff5cf7a165da096",
                    "e07853b54f018ab694572c7502297e0f17752220",
                    "package:0.1.1-beta.16.2",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "79c61d5e048c669c9eb27ebaad21987327892089daea501d0cf4185150a26f9e",
            },
            "public-beta.16.3": {
                "suiteVersion": "0.1.1-beta.16.3",
                "sourceRevisions": [
                    "1a13d6be7d5b4bc9aa03590b77b6531aefcad497",
                    "494fa69b9e348fa595eb4d55d2e11b4aa2fd4470",
                    "package:0.1.1-beta.16.3",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "9d8cca435b465c52b0ff21d7a6780f90251a805dc1d1e72b78473ca2a8338a88",
            },
            "public-beta.16.4": {
                "suiteVersion": "0.1.1-beta.16.4",
                "sourceRevisions": [
                    "64b9369559b0de2ffdc1faf1c563326c8173035c",
                    "aec6c0a3266d71f6a5f9cfa17562d8bec0ce9b17",
                    "package:0.1.1-beta.16.4",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "bc60b476803f72d5604e592647db7f50c1f00723b986ae87e7730cba79779d34",
            },
            "public-beta.16.5": {
                "suiteVersion": "0.1.1-beta.16.5",
                "sourceRevisions": [
                    "8b34d030a303aa35d6033923c8f3c38c4c25b29b",
                    "1d7a00b2742fb4d479774a4f722c6c2ef96d0601",
                    "package:0.1.1-beta.16.5",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "a090b82858c554f02d44030755f779b2827ae51e55bca750b7163d5b330472dd",
            },
            "public-beta.16.5.1": {
                "suiteVersion": "0.1.1-beta.16.5.1",
                "sourceRevisions": [
                    "20108270fb408cf562e0117de19e56978ca529a8",
                    "a5302f11398b785c24d783d07ee22f657b2d9970",
                    "package:0.1.1-beta.16.5.1",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "a4a0b43a04603a9b40354df1498e74b4b42e55158c1d3f9d68c9460db30802cf",
            },
            "public-0.2.0": {
                "suiteVersion": "0.2.0",
                "sourceRevisions": [
                    "795eae8608e0cff691880e26f159bbc3dc779a8f",
                    "fe7da3042582b9ab0deea4540db16f6b856a4a51",
                    "5c14ced12cc3c64c4be23dd8082a9ab467b7ee4c",
                    "package:0.2.0",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "700b94610f999ec50c1c39c06ee82e9083b4dc1f1749f775955c801848f1af43",
            },
            "public-0.2.1": {
                "suiteVersion": "0.2.1",
                "sourceRevisions": ["package:0.2.1"],
                "settingsStorageVersion": 1,
                "payloadDigest": "f9e16a5577dd1f3e9648fab4f6c7b308c34026a5d271208a3bd3a8a318fa4a9d",
            },
            "source-0.2.1": {
                "suiteVersion": "0.2.1",
                "sourceRevisions": [
                    "29a588a9d3ec82a5d5c75cc76e8f745f5c9ae629",
                    "5698d93d55bce8ec0494a95c98e9882265615354",
                    "cab07a0897df090c6d8de32e6073912109a7beca",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "f9e16a5577dd1f3e9648fab4f6c7b308c34026a5d271208a3bd3a8a318fa4a9d",
            },
            "public-0.2.2": {
                "suiteVersion": "0.2.2",
                "sourceRevisions": ["package:0.2.2"],
                "settingsStorageVersion": 1,
                "payloadDigest": "b2abbef69091df607c6b540c4a0edb8a37cd76a402d4c9efd862b5dab3cd602f",
            },
            "source-0.2.2": {
                "suiteVersion": "0.2.2",
                "sourceRevisions": [
                    "5380c0db9aaf076c985835bb2eea31df8ec2652a",
                    "d20f0526b12684453252fe2d722e996fedfe5eab",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "b2abbef69091df607c6b540c4a0edb8a37cd76a402d4c9efd862b5dab3cd602f",
            },
            "public-0.2.3": {
                "suiteVersion": "0.2.3",
                "sourceRevisions": ["package:0.2.3"],
                "settingsStorageVersion": 1,
                "payloadDigest": "97bdf62db126f34b1dafe576e8eeb6889227c100a4f5ec91d0053bdcfb7b8432",
            },
            "source-0.2.3": {
                "suiteVersion": "0.2.3",
                "sourceRevisions": [
                    "a8fc782b6c10cd65c64ab8e3a8d8e1a3157b04f3",
                    "41002a830027faaac2a8436eea6f6aae0dcca4b5",
                    "80fe4cd99062e5b29e001e6a57c6f55c78cc0709",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "97bdf62db126f34b1dafe576e8eeb6889227c100a4f5ec91d0053bdcfb7b8432",
            },
            "public-0.2.4": {
                "suiteVersion": "0.2.4",
                "sourceRevisions": ["package:0.2.4"],
                "settingsStorageVersion": 1,
                "payloadDigest": "685e88c5bddf448be0f0e1b4f092edfa747c487d4c7993f1fc20af11c7a59496",
            },
            "source-0.2.4": {
                "suiteVersion": "0.2.4",
                "sourceRevisions": [
                    "12763c6874a9af02fa8e038ab520a409c60f8dc2",
                    "700180efd0660186c160343392979111fd924542",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "685e88c5bddf448be0f0e1b4f092edfa747c487d4c7993f1fc20af11c7a59496",
            },
            "public-0.2.5": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["package:0.2.5"],
                "settingsStorageVersion": 1,
                "payloadDigest": "183f0a6d0308fbeb5ddb76ca227651dbc8c97d6f57fe0846e05300d18a310468",
            },
            "source-0.2.5": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["9b8f1ad55a8975672c6f40e53d48c5ed5da3bc94"],
                "settingsStorageVersion": 1,
                "payloadDigest": "546fb54b2ec28ff00dfe00ddbf12b2868e9e1f2d0ddd9d8cd2a1c26016531c84",
            },
            "source-0.2.5-6263322": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["6263322d6082c9c07b0e122cdadaada2b3005413"],
                "settingsStorageVersion": 1,
                "payloadDigest": "ae28a41ccb563b8efb854e8e35c55cecf663982c66bef566ee6d45f2848bf286",
            },
            "source-0.2.5-8c4364c": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["8c4364c428c48229ec215ad4c5c0736b5e428f48"],
                "settingsStorageVersion": 1,
                "payloadDigest": "971aac28b1547e5b27da6c9fbe53f296c5765b5bc3da06a67916b401da45aff0",
            },
            "source-0.2.5-d60e07e": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["d60e07efbae6f7dd140d43e2dd497a33ec857970"],
                "settingsStorageVersion": 1,
                "payloadDigest": "c94b5a2f2b49680c969dd99ab5db122617bac5d3f56c7e45c33e3a78669677be",
            },
            "source-0.2.5-c11aa04": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["c11aa04e499266a6f3e19ccc61077e8337be0e59"],
                "settingsStorageVersion": 1,
                "payloadDigest": "0f75cf10be7ba7fa5e8ac2aba91b342c1c4528f6b9744f1f9beab3556b4d95cf",
            },
            "source-0.2.5-1cd9035": {
                "suiteVersion": "0.2.5",
                "sourceRevisions": ["1cd90352523596ca055afd1a548cd5f8a8370495"],
                "settingsStorageVersion": 1,
                "payloadDigest": "96dc3154fcb2a1548673f71fc9d5a320b723e9b23f8509869206472247ac18d9",
            },
            "source-0.0.1-9d436cd": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["9d436cd105cb7993b32c22e7e09f937fcb19e0dc"],
                "settingsStorageVersion": 1,
                "payloadDigest": "360c003dfaf3fcfdf8289b51de635bc0fe023f615d66812b20fd219ccb8bb1cd",
            },
            "public-0.0.1": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["package:0.0.1"],
                "settingsStorageVersion": 1,
                "payloadDigest": "0c4be7772adef1894aca11cd026681fdbd447f9336ef74c1d90232aabbb4db51",
            },
            "source-0.0.1-774ae8a": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["774ae8aeeef6b8e9bdbb603326ec6e4442c6cb6b"],
                "settingsStorageVersion": 1,
                "payloadDigest": "360c003dfaf3fcfdf8289b51de635bc0fe023f615d66812b20fd219ccb8bb1cd",
            },
            "source-0.0.1-14787a8": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["14787a8c1a5b7e27a81f780034437865f2701b54"],
                "settingsStorageVersion": 1,
                "payloadDigest": "fdda224874f612b09240342661326d75879ddcc387edc3fa1c70ee4d8a78f1f1",
            },
            "source-0.0.1-5e0b897": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["5e0b897b036425a0afecb45c371ec5274cfd9ad6"],
                "settingsStorageVersion": 1,
                "payloadDigest": "ab9273a0646fcb697c5b0c68477f03af41bddf6c41a00d1e1fe2f983e12bc4e2",
            },
            "source-0.0.1-2088619": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["2088619f07790947145c9096bf9c1b6c29c3c888"],
                "settingsStorageVersion": 1,
                "payloadDigest": "57ec91ecbd88590656dc9179f6ca7b28613fc138e2c133bfc39ca77d39be4d18",
            },
            "source-0.0.1-79447d2": {
                "payloadDigest": "b3ed928583b621cca0d0c637dbfb5e27e1eae401380522613202713b8e2f4f6c",
                "settingsStorageVersion": 1,
                "sourceRevisions": [
                    "79447d23c438d5a4ecb800ad785eaeb053a96769"
                ],
                "suiteVersion": "0.0.1"
            },
            "source-0.0.1-9ce9c48": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["9ce9c487948b39182694c5cf9030159973c85786"],
                "settingsStorageVersion": 1,
                "payloadDigest": "42aeb9d0c2d0bc147a055f8a562a0c6c83ef5ffb701e293cba2639bfdc78056a",
            },
            "source-0.0.1-13d8c72": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["13d8c72be560892febc081e300b12bb74ee6fcf2"],
                "settingsStorageVersion": 1,
                "payloadDigest": "56c9f73b731c6928b7013fb9a520b71163b80e564af74a63f8f4639e78ad18e9",
            },
            "source-0.0.1-3966922": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["3966922e0e32d8ac2a6b7a1bed1534851a609ef2"],
                "settingsStorageVersion": 1,
                "payloadDigest": "5be98c3d368eabb64231f93b242cab3a76cceaac1e37a505c63ee470a133ae5d",
            },
            "source-0.0.1-3ff6d0d": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["3ff6d0d3c86c663a4e55abf536d1b2e44208e73f"],
                "settingsStorageVersion": 1,
                "payloadDigest": "1d211d851f8260b84330f85adacb322b6cd6cb7b072ae4127d1b5893f87338f6",
            },
            "source-0.0.1-01c484a": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["01c484a224b6f53da263fdc03221eac720c49100"],
                "settingsStorageVersion": 1,
                "payloadDigest": "dfbdb7fea71a826a5cea00cdd21adad3181a16ca5bac23cf0c8aa5104cc05ced",
            },
            "source-0.0.1-842e5d0": {
                "suiteVersion": "0.0.1",
                "sourceRevisions": ["842e5d0ab8064175042bee2ebd651feebe2c1640"],
                "settingsStorageVersion": 1,
                "payloadDigest": "0c4be7772adef1894aca11cd026681fdbd447f9336ef74c1d90232aabbb4db51",
            },
            "public-1.0.1": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["package:1.0.1"],
                "settingsStorageVersion": 1,
                "payloadDigest": "5dc230e8e68e0ec6cb26bb2f2cabe6fda4939577b34513773d650d3626e05cd7",
            },
            "source-1.0.1-5bcdfd7": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["5bcdfd78769c8c12d6543b7ccf67a9fff809dda7"],
                "settingsStorageVersion": 1,
                "payloadDigest": "5dc230e8e68e0ec6cb26bb2f2cabe6fda4939577b34513773d650d3626e05cd7",
            },
            "source-1.0.1-589fd22": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": [
                    "589fd22c021617d144a5ffee5881ac6304d7a7d4",
                    "a0035ec5e4fe145fb4b96fb54a8720270c1978a7",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "be39d0fb297c2769dc220cabbbe3e1990b9b063740bfcd4c65be6bade02aed3b",
            },
            "source-1.0.1-fd06639": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["fd06639dcd905e0ccc2b025acbfe97b23c1e3ecd"],
                "settingsStorageVersion": 1,
                "payloadDigest": "9b2b27152789d5c9c3817fa889bffa06d504850c935d5a889bad9b1b0b115490",
            },
            "source-1.0.1-a73c1d9": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["a73c1d9123704a869cddd5fdae0551325fee1f0d"],
                "settingsStorageVersion": 1,
                "payloadDigest": "12cf87611583ade59b20afebf14f5c6c5f8d79850e1bf8f99b1db2936712965a",
            },
            "source-1.0.1-3b14594": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["3b145948458fac56dd2e0182d95e93ad06488a0f"],
                "settingsStorageVersion": 1,
                "payloadDigest": "cdb8016f3885569acee25bd86f60dc37e893105722f88a07cd0b65c58e6231c0",
            },
            "source-1.0.1-3189e13": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["3189e1352c9517212c7730d968601ae18516581f"],
                "settingsStorageVersion": 1,
                "payloadDigest": "28c67943f55a0f22766d7a2ee834163fd1042e20a7a80e39dd9117904dd34698",
            },
            "source-1.0.1-1056fd3": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["1056fd357b9961f050dbfe48c190a535e8a9efa9"],
                "settingsStorageVersion": 1,
                "payloadDigest": "b511e24decad2bfda6f075dcc17ff4003073bace4d71beb58ec9ca42bd5efece",
            },
            "source-1.0.1-c5fa32b": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["c5fa32bd7c0cc2269b8b8b1228adda5163380608"],
                "settingsStorageVersion": 1,
                "payloadDigest": "576228ee1445733225beff8433c8dd839b4746381f8f201d6ece0298726b1d21",
            },
            "source-1.0.1-a554358": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["a554358a5fd4c41eedf6c548d423c6652272b1fe"],
                "settingsStorageVersion": 1,
                "payloadDigest": "bcf199507bb02c8299f7774567c1f02c9faf46c2f1b34cc33c1a7b43e984469d",
            },
            "source-1.0.1-bd7f6b5": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["bd7f6b599cfae5d65134e072e23885a4c46819da"],
                "settingsStorageVersion": 1,
                "payloadDigest": "49b48aea3d3da6db4b404db063b7d6d3a10f8877bee2a9b5a86a9858664564ed",
            },
            "source-1.0.1-a94eb3b": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["a94eb3b00eccd3fba9cc1f7b98512602daf9d6a9"],
                "settingsStorageVersion": 1,
                "payloadDigest": "2fdfe4eaaed3f96345e8add15737f418a81610adb2f7fa9d4c073ddc88826d28",
            },
            "source-1.0.1-fac588a": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["fac588a61a3fc340be873398b9a2491ede03feff"],
                "settingsStorageVersion": 1,
                "payloadDigest": "2c4f3045198bd249356c50ca1050041a07e77f88c7beaec543c963b3e53dbef1",
            },
            "source-1.0.1-75dec63": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["75dec63937fa5a8a191416a2e6acfed06a5b6f9b"],
                "settingsStorageVersion": 1,
                "payloadDigest": "cefaa3b9b9c93e080f4f285ec08e5b08e102d1ad6d082e192914dab0088aa5d4",
            },
            "source-1.0.1-b61a1b0": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["b61a1b019556ffa176b92dc5bd6cb7e846e32e73"],
                "settingsStorageVersion": 1,
                "payloadDigest": "42f679d68d437601a54d5d1ecfae47d2b6beb5ed9b6cb023575f6266f9a400f9",
            },
            "source-1.0.1-ff72db6": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["ff72db6bb9a8de3ad911a5c7286f3b0dfe3bd20d"],
                "settingsStorageVersion": 1,
                "payloadDigest": "427aa4f8450c7a7d4f099e526d85833c63d20e5881041d4fd496758ead155337",
            },
            "source-1.0.1-f32c495": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["f32c495c596c08e8b97f5e2bbbda0a93ade7f576"],
                "settingsStorageVersion": 1,
                "payloadDigest": "86224c0bcaa5ee0529667f12d2b08e60b78636a83db89eed246693453bd22701",
            },
            "source-1.0.1-89ee432": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["89ee432d9069df421b2108298615475537f43402"],
                "settingsStorageVersion": 1,
                "payloadDigest": "ef03a15fd731fce0136d7eb9ca99d035282ffea8f3611b526a1749cec65d7e40",
            },
            "source-1.0.1-362f41e": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["362f41e66815409aa9f01714212faf2779dc5044"],
                "settingsStorageVersion": 1,
                "payloadDigest": "5f3a5f791af86a4c4c22de7722906fa5db2762c8f94d67656092fc7c91e25a5c",
            },
            "source-1.0.1-2c59d26": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["2c59d26fc2b712b714cddf0151a3c8eb004d1f59"],
                "settingsStorageVersion": 1,
                "payloadDigest": "d8dc81f8a5c3b32929c9d7c5ccffecc218420c9a87eac64f30715db043ff0a16",
            },
            "source-1.0.1-0770e95": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["0770e95a119fe896f0917109ef4bfb48a15132b7"],
                "settingsStorageVersion": 1,
                "payloadDigest": "d8dc81f8a5c3b32929c9d7c5ccffecc218420c9a87eac64f30715db043ff0a16",
            },
            "source-1.0.1-be07e8e": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["be07e8e4a367c8f5ad6f6f10e21413b7fb3e1b11"],
                "settingsStorageVersion": 1,
                "payloadDigest": "f908acfc291726a1b6f787c1a035bd79bf80ec2c3beb12936a5c88c7460f615b",
            },
            "source-1.0.1-891f1f9": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["891f1f9f4e3851a70d1a5c06b7f72888618b2d9a"],
                "settingsStorageVersion": 1,
                "payloadDigest": "f908acfc291726a1b6f787c1a035bd79bf80ec2c3beb12936a5c88c7460f615b",
            },
            "source-1.0.1-7d9786a": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["7d9786a951b63e06d6aba57686ea952ba3467e76"],
                "settingsStorageVersion": 1,
                "payloadDigest": "2927ff59b130d92d18d47b35ca80edb5f964a74902d24a627b29e3a3cb816af1",
            },
            "source-1.0.1-2173d56": {
                "suiteVersion": "1.0.1",
                "sourceRevisions": ["2173d56fb6c4f8ad68f0cb0491fab70ffdf6fe1b"],
                "settingsStorageVersion": 1,
                "payloadDigest": "84d6499023df94b9824c66055319243e48d0d06c2636561188ba6ddb8641442a",
            },
            "public-1.0.0": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": [
                    "401084f5f8f19613cd4642a45be5957a35b8b54b",
                    "package:1.0.0",
                ],
                "settingsStorageVersion": 1,
                "payloadDigest": "a21b108c6baa84ad92af5c61e2ea8a404792299f1021781585a28d8615b03263",
            },
            "source-1.0.0-8f70f57": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["8f70f57af2d2b2cee2c8ad020f27309c53eb9482"],
                "settingsStorageVersion": 1,
                "payloadDigest": "9b086f6e9da85e05a532a9ffa6f66204f8ba4616b725c9778dc9922bbfd3f3be",
            },
            "source-1.0.0-e1fa990": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["e1fa990b63336d75f811420ae236be1553447582"],
                "settingsStorageVersion": 1,
                "payloadDigest": "9b086f6e9da85e05a532a9ffa6f66204f8ba4616b725c9778dc9922bbfd3f3be",
            },
            "source-1.0.0-17cb0fb": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["17cb0fbdb01545ee1f96ad8bd6da0718aa45cb82"],
                "settingsStorageVersion": 1,
                "payloadDigest": "cdfc4d6d3f9384e007bc7b974b4113dd4cd3a7d516430c3a71244406c0980648",
            },
            "source-1.0.0-dcb8639": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["dcb86393030dade0d57ae36ba51835bec4b69ab0"],
                "settingsStorageVersion": 1,
                "payloadDigest": "3fa227f6fbcd05af4e0fd6b408774d6f719b5d266c281405299e942e6afcf798",
            },
            "source-1.0.0-e49711a": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["e49711aeddd5cb077c5a0cd61672ddb1c76bf897"],
                "settingsStorageVersion": 1,
                "payloadDigest": "77c5043f242d5c3b07bc80ce694c43a57f675d0a384d0b5259a89baf8eed687a",
            },
            "source-1.0.0-c777856": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["c7778561404045f775269d7df98c1eda115b72de"],
                "settingsStorageVersion": 1,
                "payloadDigest": "4cc146a4b45da63ba54618e881dfa5351d30a7ec8bb2c39b2f46167fc87e3855",
            },
            "source-1.0.0-6215b14": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["6215b14b13d7318ec371cc67ca186492f9e8eb73"],
                "settingsStorageVersion": 1,
                "payloadDigest": "9b086f6e9da85e05a532a9ffa6f66204f8ba4616b725c9778dc9922bbfd3f3be",
            },
            "source-1.0.0-5a02876": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["5a028769a2f931392e0526c8d959df96c2679fac"],
                "settingsStorageVersion": 1,
                "payloadDigest": "500aa70d3a7bcd34b8873950a518dcde1b4095c3e2b833ff54fad43b4edb6b31",
            },
            "source-1.0.0-74c2563": {
                "suiteVersion": "1.0.0",
                "sourceRevisions": ["74c256366f084087381eacbe5a65351adfc3bb72"],
                "settingsStorageVersion": 1,
                "payloadDigest": "aac0295d9a45e99d7c18b88f25edde743abfceaac83db35601367a0154993f3e",
            },
        }
        self.assertEqual(set(states), set(expected))
        for identity_id, pinned in expected.items():
            with self.subTest(identity=identity_id):
                state = states[identity_id]
                for field, value in pinned.items():
                    self.assertEqual(state[field], value)
                expected_roster_size = (
                    27
                    if pinned["suiteVersion"] == "0.2.5"
                    or identity_id in {
                        "source-0.0.1-9d436cd", "source-0.0.1-774ae8a",
                        "source-0.0.1-14787a8", "source-0.0.1-5e0b897",
                        "source-0.0.1-2088619", "source-0.0.1-79447d2",
                        "source-0.0.1-9ce9c48", "source-0.0.1-13d8c72",
                        "source-0.0.1-3966922", "source-0.0.1-3ff6d0d",
                        "source-0.0.1-01c484a",
                        "source-0.0.1-842e5d0",
                        "public-0.0.1", "public-1.0.0", "public-1.0.1",
                        "source-1.0.1-5bcdfd7",
                        "source-1.0.1-589fd22",
                        "source-1.0.1-fd06639",
                        "source-1.0.1-a73c1d9",
                        "source-1.0.1-3b14594",
                        "source-1.0.1-3189e13",
                        "source-1.0.1-1056fd3",
                        "source-1.0.1-c5fa32b",
                        "source-1.0.1-a554358",
                        "source-1.0.1-bd7f6b5",
                        "source-1.0.1-a94eb3b",
                        "source-1.0.1-b61a1b0",
                        "source-1.0.1-75dec63",
                        "source-1.0.1-fac588a",
                        "source-1.0.1-ff72db6",
                        "source-1.0.1-f32c495",
                        "source-1.0.1-89ee432",
                        "source-1.0.1-362f41e",
                        "source-1.0.1-2c59d26",
                        "source-1.0.1-0770e95",
                        "source-1.0.1-be07e8e", "source-1.0.1-891f1f9",
                        "source-1.0.1-7d9786a",
                        "source-1.0.1-2173d56",
                        "source-1.0.0-6215b14", "source-1.0.0-8f70f57",
                        "source-1.0.0-e1fa990", "source-1.0.0-17cb0fb",
                        "source-1.0.0-dcb8639", "source-1.0.0-e49711a",
                        "source-1.0.0-c777856", "source-1.0.0-5a02876",
                        "source-1.0.0-74c2563"
                    }
                    else 24
                )
                self.assertEqual(len(state["pluginIds"]), expected_roster_size)
                self.assertEqual(
                    set(state["pluginDigests"]), set(state["pluginIds"])
                )
                digest = hashlib.sha256(b"shibumi-suite-payload-v1\0")
                for plugin_id, plugin_digest in sorted(
                    state["pluginDigests"].items()
                ):
                    digest.update(plugin_id.encode("utf-8"))
                    digest.update(b"\0")
                    digest.update(plugin_digest.encode("ascii"))
                    digest.update(b"\0")
                self.assertEqual(digest.hexdigest(), state["payloadDigest"])

        # Archived public releases keep the original namespace; the current
        # package identity uses the active Shinigami roster.
        archived_roster = set(states["public-0.2.4"]["pluginIds"])
        self.assertTrue(all(plugin.startswith("hancore.shibumi.")
                            for plugin in archived_roster))
        current_roster = set(Suite.load(ROOT).plugins)
        self.assertFalse(archived_roster.intersection(current_roster))
        self.assertEqual(set(states["public-0.2.5"]["pluginIds"]), current_roster)
        self.assertEqual(
            set(states["source-0.0.1-9d436cd"]["pluginIds"]), current_roster
        )
        self.assertEqual(set(states["public-0.0.1"]["pluginIds"]), current_roster)
        self.assertEqual(
            set(states["source-0.0.1-774ae8a"]["pluginIds"]), current_roster
        )
        self.assertEqual(
            set(states["source-0.0.1-14787a8"]["pluginIds"]), current_roster
        )
        self.assertEqual(
            set(states["source-0.0.1-5e0b897"]["pluginIds"]), current_roster
        )
        self.assertEqual(
            set(states["source-0.0.1-2088619"]["pluginIds"]), current_roster
        )
        self.assertEqual(
            states["source-0.0.1-774ae8a"]["pluginDigests"],
            states["source-0.0.1-9d436cd"]["pluginDigests"],
        )
        current_suite = Suite.load(ROOT)
        current_digests = {
            plugin_id: current_suite.plugins[plugin_id].payload_digest()
            for plugin_id in current_suite.plugins
        }
        self.assertNotEqual(
            states["public-0.0.1"]["pluginDigests"], current_digests
        )
        self.assertNotIn(
            "package:0.1.1-beta.12",
            states["public-beta.12"]["sourceRevisions"],
        )

        aur_check = (ROOT / "scripts/check-aur-package").read_text(
            encoding="utf-8"
        )
        state_list_marker = "and (.states | map(.id)) == ["
        self.assertEqual(aur_check.count(state_list_marker), 1)
        aur_state_list = aur_check.split(state_list_marker, 1)[1].split("]", 1)[0]
        self.assertEqual(
            json.loads(f"[{aur_state_list}]"),
            [item["id"] for item in contract["states"]],
        )

    def test_package_boundary_has_no_user_mutation_hook(self) -> None:
        pkgbuild = (ROOT / "packaging/aur/PKGBUILD").read_text(encoding="utf-8")
        self.assertIn('/usr/share/$pkgname', pkgbuild)
        self.assertIn('"$pkgdir/usr/bin/shinigami-shell"', pkgbuild)
        self.assertNotIn("$HOME", pkgbuild)
        self.assertNotIn(".config/omarchy", pkgbuild)
        self.assertIn(
            'contracts/backend-boundary-v1.json',
            pkgbuild,
        )
        self.assertIn("contracts/lifecycle-predecessors-v1.json", pkgbuild)
        aur_check = (ROOT / "scripts/check-aur-package").read_text(
            encoding="utf-8"
        )
        self.assertIn("scripts/check-production-boundary", aur_check)
        self.assertIn('"refs/tags/$tag^{}"', aur_check)
        self.assertIn('remote_commit == "$head_commit"', aur_check)
        self.assertIn('remote_tag_output=$(git ls-remote', aur_check)
        self.assertIn('cannot resolve remote v%s', aur_check)
        hooks = list((ROOT / "packaging").rglob("*.install"))
        hooks += list((ROOT / "packaging").rglob("*.hook"))
        self.assertEqual(hooks, [])

    def test_release_workflow_uses_curated_notes(self) -> None:
        version = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
        workflow = (ROOT / ".github/workflows/package-release.yml").read_text(
            encoding="utf-8"
        )
        notes = ROOT / f".github/release-notes/v{version}.md"
        self.assertTrue(notes.is_file())
        self.assertIn('--notes-file "$notes_file"', workflow)
        self.assertNotIn("--generate-notes", workflow)

    def test_release_channel_distinguishes_prerelease_and_stable_versions(self) -> None:
        selector = ROOT / "scripts/release-channel-flag"
        for version, expected in (
            ("0.1.1-beta.8", "--prerelease"),
            ("0.1.1-rc.1+build.7", "--prerelease"),
            ("0.1.1", "--latest"),
            ("0.2.0", "--latest"),
            ("1.0.0+build.7", "--latest"),
        ):
            with self.subTest(version=version):
                result = subprocess.run(
                    [str(selector), version],
                    check=True,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.stdout.strip(), expected)

        for version in (
            "",
            "stable",
            "1.2",
            "01.2.3",
            "1.2.3-",
            "1.2.3-alpha..1",
            "1.2.3-01",
            "1.2.3+",
        ):
            with self.subTest(invalid_version=version):
                result = subprocess.run(
                    [str(selector), version],
                    check=False,
                    capture_output=True,
                    text=True,
                )
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")

        workflow = (ROOT / ".github/workflows/package-release.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            'release_channel=$(scripts/release-channel-flag "$version")',
            workflow,
        )
        self.assertIn('            "$release_channel" \\', workflow)
        self.assertNotIn("            --prerelease \\", workflow)

    def test_release_workflow_pins_checkout_v7_without_persisted_tokens(self) -> None:
        workflow = (ROOT / ".github/workflows/package-release.yml").read_text(
            encoding="utf-8"
        )
        checkout_uses = [
            line.strip()
            for line in workflow.splitlines()
            if "uses: actions/checkout@" in line
        ]
        expected = (
            "uses: actions/checkout@"
            "3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1"
        )
        self.assertEqual(checkout_uses, [expected, expected, expected])
        self.assertEqual(workflow.count("persist-credentials: false"), 3)
        self.assertNotIn("persist-credentials: true", workflow)

    def test_release_workflow_rehearses_the_installed_aur_package(self) -> None:
        workflow = (ROOT / ".github/workflows/package-release.yml").read_text(
            encoding="utf-8"
        )
        self.assertIn("archlinux:base-devel", workflow)
        self.assertIn('"$GITHUB_WORKSPACE:/src:ro"', workflow)
        self.assertIn("scripts/rehearse-aur-package", workflow)
        rehearsal = (ROOT / "scripts/rehearse-aur-package").read_text(encoding="utf-8")
        self.assertIn("usr/share/shinigami-shell/contracts/backend-boundary-v1.json", rehearsal)
        self.assertIn("usr/share/shinigami-shell/contracts/lifecycle-predecessors-v1.json", rehearsal)
        self.assertIn("verify_package_inventory(extract)", rehearsal)
        self.assertIn("check-production-boundary", rehearsal)
        self.assertIn("Suite.load(payload)", rehearsal)
        self.assertIn('"--root"', rehearsal)
        self.assertNotIn("chown -R builder:builder /src", workflow)

    def test_release_workflow_requires_revision_bound_lifecycle_evidence(self) -> None:
        workflow = (ROOT / ".github/workflows/package-release.yml").read_text(
            encoding="utf-8"
        )
        collector = (ROOT / "scripts/collect-release-evidence").read_text(
            encoding="utf-8"
        )
        for contract in (
            "python3 tests/test_shinigami_manager.py",
            "python3 tests/test_lifecycle_admission.py",
            "python3 tests/test_inc013_drain_contract.py",
            "scripts/collect-release-evidence",
            '"dist/shinigami-shell-$version.release-evidence.json"',
        ):
            self.assertIn(contract, workflow)
        for gate in (
            "tests/shinigami-suite-quattro-dry-run.sh",
            "tests/shinigami-suite-quattro-runtime.sh",
            "omarchy-installed-package-contract-regression.sh",
            "omarchy-installed-source-parity-contract-regression.sh",
            "native-catalog-resource-regression.py",
            "omarchy-agents-contract-regression.sh",
            "omarchy-forward-compat-contract-regression.sh",
        ):
            self.assertIn(gate, collector)
        ruby_parser = """
require "json"
require "yaml"
workflow = YAML.safe_load(File.read(ARGV.fetch(0)), aliases: false)
puts JSON.generate(workflow.fetch("jobs"))
"""
        parsed = subprocess.run(
            ["ruby", "-e", ruby_parser, str(ROOT / ".github/workflows/package-release.yml")],
            check=True,
            capture_output=True,
            text=True,
        )
        jobs = json.loads(parsed.stdout)
        self.assertEqual(set(jobs), {"package-contract", "release-validation", "github-release"})
        self.assertEqual(jobs["package-contract"]["timeout-minutes"], 60)
        self.assertEqual(jobs["package-contract"]["permissions"], {"contents": "read"})
        self.assertEqual(jobs["release-validation"]["needs"], "package-contract")
        self.assertEqual(jobs["release-validation"]["timeout-minutes"], 240)
        self.assertEqual(jobs["release-validation"]["permissions"], {"contents": "read"})
        self.assertEqual(
            jobs["release-validation"]["runs-on"],
            ["self-hosted", "linux", "shinigami-validation"],
        )
        self.assertEqual(jobs["github-release"]["needs"], "release-validation")
        self.assertEqual(jobs["github-release"]["timeout-minutes"], 30)
        self.assertEqual(jobs["github-release"]["permissions"], {"contents": "write"})
        self.assertEqual(jobs["github-release"]["runs-on"], "ubuntu-24.04")
        self.assertIn("cancel-in-progress: true", workflow)
        self.assertIn(
            "actions/upload-artifact@ea165f8d65b6e75b540449e92b4886f43607fa02",
            workflow,
        )
        self.assertIn("--no-recursion --null --verbatim-files-from", workflow)
        self.assertIn('--files-from="$logs_manifest"', workflow)
        self.assertNotIn(
            '-C dist -cf - "shinigami-shell-$version.release-evidence.logs"',
            workflow,
        )
        self.assertIn("validate_log_inventory(log_dir, results)", collector)
        self.assertIn(
            "actions/download-artifact@d3f86a106a0bac45b974a628896c90dbdf5c8093",
            workflow,
        )
        self.assertIn('--expected-commit "$GITHUB_SHA"', workflow)
        self.assertEqual(workflow.count('tag_output=$(git ls-remote --tags origin'), 2)
        self.assertIn('gh release create "$tag"', workflow)
        self.assertIn('gh release view "$tag" --json isDraft,tagName', workflow)
        self.assertIn('gh release upload "$tag" "${assets[@]}" --clobber', workflow)
        self.assertIn('--draft \\', workflow)
        self.assertIn('gh release download "$tag"', workflow)
        self.assertEqual(workflow.count('gh release download "$tag" --dir'), 2)
        self.assertIn('gh release edit "$tag" --draft=false', workflow)
        self.assertLess(
            workflow.rindex('gh release download "$tag"'),
            workflow.index('gh release edit "$tag" --draft=false'),
        )

    def test_publication_admission_requires_the_resource_gate_to_pass(self) -> None:
        workflow_path = ROOT / ".github/workflows/package-release.yml"
        ruby_parser = """
require "json"
require "yaml"
workflow = YAML.safe_load(File.read(ARGV.fetch(0)), aliases: false)
puts JSON.generate(workflow.fetch("jobs"))
"""
        parsed = subprocess.run(
            ["ruby", "-e", ruby_parser, str(workflow_path)],
            check=True,
            capture_output=True,
            text=True,
        )
        jobs = json.loads(parsed.stdout)
        validation_steps = jobs["release-validation"]["steps"]
        inventory_step = next(
            step for step in validation_steps
            if step.get("name") == "Verify version and exact local asset inventory"
        )
        run = inventory_step["run"]
        prefix = 'jq -e --arg commit "$GITHUB_SHA" --arg version "$version" \'\n'
        filter_start = run.index(prefix) + len(prefix)
        filter_end = run.index('\n\' "$evidence"', filter_start)
        admission_filter = run[filter_start:filter_end]
        self.assertIn('select(.id == "native-catalog-resource")', admission_filter)

        commit = "a" * 40
        base_evidence = {
            "passed": True,
            "candidate": {
                "kind": "clean-commit",
                "version": "0.1.1-beta.test",
                "baseCommit": commit,
            },
            "finalInputValidation": {"status": "passed"},
        }
        cases = (
            (
                "passed-control",
                [
                    {"id": "lifecycle-admission", "status": "passed"},
                    {"id": "native-catalog-resource", "status": "passed"},
                ],
                True,
            ),
            (
                "absent",
                [{"id": "lifecycle-admission", "status": "passed"}],
                False,
            ),
            (
                "failed",
                [
                    {"id": "lifecycle-admission", "status": "passed"},
                    {"id": "native-catalog-resource", "status": "failed"},
                ],
                False,
            ),
        )
        for name, commands, expected in cases:
            with self.subTest(case=name):
                evidence = {**base_evidence, "commands": commands}
                admitted = subprocess.run(
                    [
                        "jq",
                        "-e",
                        "--arg",
                        "commit",
                        commit,
                        "--arg",
                        "version",
                        "0.1.1-beta.test",
                        admission_filter,
                    ],
                    input=json.dumps(evidence),
                    text=True,
                    capture_output=True,
                )
                self.assertEqual(admitted.returncode == 0, expected, admitted.stderr)

    def test_quattro_uninstall_assertion_rejects_all_suite_leftovers(self) -> None:
        runtime = (ROOT / "tests/shinigami-suite-quattro-runtime.sh").read_text(
            encoding="utf-8"
        )
        helper_start = runtime.index("assert_uninstalled_arm() {\n")
        helper_end = runtime.index("\n}\n\nrun_keep_settings_cycle()", helper_start) + 3
        helper = runtime[helper_start:helper_end]

        with tempfile.TemporaryDirectory(
            prefix="shinigami-quattro-uninstall."
        ) as temporary:
            root = Path(temporary)
            harness = root / "assert-uninstalled"
            harness.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                "config_home=$1\n"
                "state_home=$2\n"
                "cache_home=$3\n"
                "fail() { printf 'fixture fail: %s\\n' \"$*\" >&2; exit 1; }\n"
                "shell_ipc() { if [[ $* == 'shell ping' ]]; then printf 'ok\\n'; "
                "else printf '%s\\n' \"$(<\"$config_home/omarchy/shell.json\")\"; fi; }\n"
                f"{helper}\n"
                "assert_uninstalled_arm\n",
                encoding="utf-8",
            )
            harness.chmod(0o755)

            cases = (
                (
                    "audio-directory",
                    "plugin",
                    "fixture fail: Shinigami plugin entry remains after uninstall\n",
                ),
                (
                    "dangling-state",
                    "state",
                    "fixture fail: suite state remains after uninstall\n",
                ),
                (
                    "dangling-cache",
                    "cache",
                    "fixture fail: suite cache remains after uninstall\n",
                ),
                ("clean-control", "clean", ""),
            )
            for name, leftover, expected_stderr in cases:
                with self.subTest(case=name):
                    case_root = root / name
                    config_home = case_root / "config"
                    state_home = case_root / "state"
                    cache_home = case_root / "cache"
                    plugins = config_home / "omarchy/plugins"
                    plugins.mkdir(parents=True)
                    state_home.mkdir(parents=True)
                    cache_home.mkdir(parents=True)
                    (config_home / "omarchy/shell.json").write_text(
                        "{}\n", encoding="utf-8"
                    )
                    if leftover == "plugin":
                        (plugins / "shinigami.audio").mkdir()
                    elif leftover == "state":
                        (state_home / "shinigami").symlink_to(case_root / "missing")
                    elif leftover == "cache":
                        (cache_home / "shinigami").symlink_to(case_root / "missing")

                    result = subprocess.run(
                        [
                            str(harness),
                            str(config_home),
                            str(state_home),
                            str(cache_home),
                        ],
                        text=True,
                        capture_output=True,
                    )
                    expected_exit = 0 if leftover == "clean" else 1
                    self.assertEqual(result.returncode, expected_exit, result.stderr)
                    self.assertEqual(result.stderr, expected_stderr)

    def test_quattro_kept_settings_assertion_rejects_loss_and_partial_restore(self) -> None:
        runtime = (ROOT / "tests/shinigami-suite-quattro-runtime.sh").read_text()
        helpers = runtime[runtime.index("state_settings_snapshot() {"):
                          runtime.index("run_keep_settings_cycle() {")]
        entry = {
            "id": "shinigami.state",
            "shinigamiStateSchemaVersion": 1,
            "foreignFuture": {"nested": [1, False, {"label": "Malmö"}]},
            "shinigami": {"version": 1, "presentation": {"accent": "color06"},
                        "widgets": {"G8": {"deep": [3, 2, 1]}}},
        }
        expected = json.dumps(entry, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        installed = {
            "version": 1,
            "bar": {"id": "shinigami.bar", "layout": {
                "left": ["shinigami.audio"], "center": [], "right": []}},
            "plugins": [entry, {"id": "shinigami.audio"}],
        }
        suite = Suite.load(ROOT)
        with tempfile.TemporaryDirectory(prefix="shinigami-quattro-kept-settings.") as temporary:
            root = Path(temporary)
            script = root / "assert-settings"
            script.write_text(
                "#!/usr/bin/env bash\nset -euo pipefail\n"
                "config_home=$1; state_home=$2; cache_home=$3; live_config=$4\n"
                "fail() { printf 'fixture fail: %s\\n' \"$*\" >&2; exit 1; }\n"
                "shell_ipc() {\n"
                "  case \"$*\" in\n"
                "    'shell ping') printf 'ok\\n' ;;\n"
                "    'shell listShellConfig') printf '%s\\n' \"$(<\"$live_config\")\" ;;\n"
                "    *) return 99 ;;\n"
                "  esac\n}\n"
                f"{helpers}\n"
                "case $6 in\n"
                "  uninstall) assert_uninstalled_arm \"$5\" ;;\n"
                "  reinstall) assert_settings_preserved \"$5\" reinstall ;;\n"
                "  purge) assert_uninstalled_arm ;;\n"
                "esac\n"
            )
            # Exercise the real lifecycle transformation with/without retention,
            # then execute the exact Bash/JQ assertions used by the runtime gate.
            kept, dropped = [remove_suite(
                installed, suite.plugins, root / "absent-plugins",
                "shinigami.bar", "omarchy.clock", keep,
                restore_bar={"id": "omarchy.bar", "layout": {
                    "left": [{"id": "omarchy.menu"}],
                    "center": ["omarchy.clock"], "right": []}},
            ) for keep in (True, False)]
            self.assertEqual(kept["plugins"], [entry])
            self.assertEqual(dropped["plugins"], [])
            reset = json.loads(json.dumps(kept))
            reset["plugins"][0]["shinigami"]["presentation"]["accent"] = "color01"
            partial = json.loads(json.dumps(kept))
            del partial["plugins"][0]["foreignFuture"]
            duplicate = json.loads(json.dumps(kept))
            duplicate["plugins"].append(entry)
            bad_schema = json.loads(json.dumps(kept))
            bad_schema["plugins"][0]["shinigamiStateSchemaVersion"] = 2
            cases = (
                ("retained-positive", kept, kept, "uninstall", "", ""),
                ("reinstall-positive", kept, kept, "reinstall", "", ""),
                ("without-keep-settings", dropped, dropped, "uninstall", "",
                 "keep-settings uninstall canonical State settings are missing or invalid"),
                ("reinstall-reset", reset, reset, "reinstall", "",
                 "reinstall changed the complete State settings entry"),
                ("lost-unknown-field", partial, partial, "reinstall", "",
                 "reinstall changed the complete State settings entry"),
                ("duplicate-entry", duplicate, duplicate, "uninstall", "",
                 "keep-settings uninstall canonical State settings are missing or invalid"),
                ("wrong-schema", bad_schema, bad_schema, "uninstall", "",
                 "keep-settings uninstall canonical State settings are missing or invalid"),
                ("live-reset", kept, reset, "reinstall", "",
                 "reinstall live State settings differ from file snapshot"),
                ("payload-leftover", kept, kept, "uninstall", "shinigami.state",
                 "Shinigami plugin entry remains after uninstall"),
                ("hidden-leftover", kept, kept, "uninstall", ".shinigami-stage-leftover",
                 "hidden lifecycle artifacts remain after uninstall"),
                ("purge-rejects-dormant-entry", kept, kept, "purge", "",
                 "uninstall did not restore a Shinigami-free config"),
            )
            for name, config, live, phase, leftover, diagnostic in cases:
                with self.subTest(case=name):
                    base = root / name
                    config_home, state_home, cache_home = [base / x for x in ("config", "state", "cache")]
                    plugins = config_home / "omarchy/plugins"
                    plugins.mkdir(parents=True)
                    state_home.mkdir()
                    cache_home.mkdir()
                    (config_home / "omarchy/shell.json").write_text(json.dumps(config))
                    live_path = base / "live.json"
                    live_path.write_text(json.dumps(live, sort_keys=True))
                    if leftover:
                        (plugins / leftover).mkdir()
                        (plugins / leftover / ".shinigami-managed.json").write_text("{}")
                    result = subprocess.run(
                        ["bash", str(script), str(config_home), str(state_home),
                         str(cache_home), str(live_path), expected, phase],
                        capture_output=True, text=True, timeout=10,
                    )
                    self.assertEqual(result.returncode, 1 if diagnostic else 0, result.stderr)
                    self.assertEqual(result.stderr, f"fixture fail: {diagnostic}\n" if diagnostic else "")
                    print(f"keep-settings assertion control {name}: exit={result.returncode}; "
                          f"{diagnostic or 'identical complete State entry'}", flush=True)

    def test_quattro_cleanup_rejects_foreign_units_without_systemctl(self) -> None:
        runtime = (ROOT / "tests/shinigami-suite-quattro-runtime.sh").read_text(
            encoding="utf-8"
        )
        stop_script = runtime.split(
            "cat >\"$stop_shells\" <<'STOP_SHELLS'\n", 1
        )[1].split("\nSTOP_SHELLS", 1)[0]
        with tempfile.TemporaryDirectory(prefix="shinigami-cleanup-boundary.") as temporary:
            root = Path(temporary)
            script = root / "stop-shells"
            script.write_text(stop_script, encoding="utf-8")
            script.chmod(0o755)
            service_file = root / "services"
            service_file.write_text("production-user.service\n", encoding="utf-8")
            systemctl_log = root / "systemctl.log"
            stub_bin = root / "bin"
            stub_bin.mkdir()
            systemctl = stub_bin / "systemctl"
            systemctl.write_text(
                "#!/usr/bin/env bash\nprintf '%s\\n' \"$*\" >>\"$SYSTEMCTL_LOG\"\n",
                encoding="utf-8",
            )
            systemctl.chmod(0o755)
            environment = os.environ.copy()
            environment.update({
                "PATH": f"{stub_bin}:{environment['PATH']}",
                "SYSTEMCTL_LOG": str(systemctl_log),
                "SHINIGAMI_TEST_SERVICE_FILE": str(service_file),
                "SHINIGAMI_TEST_CLEANUP_LOG": str(root / "cleanup.log"),
                "SHINIGAMI_TEST_SERVICE_PREFIX": "shinigami-runtime-Ab12Cd",
            })
            for unit in ("production-user.service", "shinigami-runtime-Ab12Cd-0.service",
                         "shinigami-runtime-Ab12Cd-33.service"):
                with self.subTest(unit=unit):
                    service_file.write_text(unit + "\n")
                    result = subprocess.run(
                        [str(script)], text=True, capture_output=True,
                        env=environment, timeout=10,
                    )
                    self.assertEqual(result.returncode, 1)
                    self.assertIn("refusing foreign fixture service", result.stderr)
                    self.assertFalse(systemctl_log.exists())
            # All 32 owned identities pass the start allowlist; a 33rd generation
            # must be refused before any launch or service-file append.
            start_script = runtime.split(
                "cat >\"$start_shell\" <<'START_SHELL'\n", 1
            )[1].split("\nSTART_SHELL", 1)[0]
            script.write_text(start_script)
            full_budget = "".join(f"shinigami-runtime-Ab12Cd-{i}.service\n"
                                  for i in range(1, 33))
            service_file.write_text(full_budget)
            result = subprocess.run(
                [str(script)], text=True, capture_output=True,
                env=environment, timeout=10,
            )
            self.assertEqual(result.returncode, 1)
            self.assertEqual(result.stderr, "isolated shell service generation limit exceeded\n")
            self.assertEqual(service_file.read_text(), full_budget)
            self.assertFalse(systemctl_log.exists())

    def test_quattro_cleanup_removal_failure_is_fatal(self) -> None:
        runtime = (ROOT / "tests/shinigami-suite-quattro-runtime.sh").read_text(
            encoding="utf-8"
        )
        helper_start = runtime.index("cleanup() {\n")
        helper_end = runtime.index("\n}\ntrap cleanup EXIT", helper_start) + 3
        cleanup = runtime[helper_start:helper_end]

        with tempfile.TemporaryDirectory(
            prefix="shinigami-cleanup-removal."
        ) as temporary:
            root = Path(temporary)
            harness = root / "cleanup"
            harness.write_text(
                "#!/usr/bin/env bash\n"
                "set -euo pipefail\n"
                "tmpdir=$1\n"
                "stop_shells=\n"
                "cleanup_log=\n"
                "service_prefix=shinigami-runtime-Ab12Cd\n"
                "cleanup_probe_armed=0\n"
                "failed=0\n"
                f"{cleanup}\n"
                "cleanup\n",
                encoding="utf-8",
            )
            harness.chmod(0o755)

            failed_scratch = root / "failed-scratch"
            failed_scratch.mkdir()
            (failed_scratch / "sentinel").write_text("retained\n", encoding="utf-8")
            stub_bin = root / "bin"
            stub_bin.mkdir()
            rm_stub = stub_bin / "rm"
            rm_stub.write_text("#!/usr/bin/env bash\nexit 73\n", encoding="utf-8")
            rm_stub.chmod(0o755)
            environment = os.environ.copy()
            environment["PATH"] = f"{stub_bin}:{environment['PATH']}"
            failed = subprocess.run(
                [str(harness), str(failed_scratch)],
                text=True,
                capture_output=True,
                env=environment,
            )
            self.assertEqual(failed.returncode, 1, failed.stderr)
            self.assertTrue((failed_scratch / "sentinel").is_file())
            self.assertIn(
                "Runtime fixture temporary directory cleanup failed",
                failed.stderr,
            )

            removed_scratch = root / "removed-scratch"
            removed_scratch.mkdir()
            (removed_scratch / "sentinel").write_text("removed\n", encoding="utf-8")
            removed = subprocess.run(
                [str(harness), str(removed_scratch)],
                text=True,
                capture_output=True,
            )
            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertFalse(removed_scratch.exists())
            self.assertFalse(removed_scratch.is_symlink())

    def test_release_evidence_collector_declares_unique_complete_gates(self) -> None:
        result = subprocess.run(
            [str(ROOT / "scripts/collect-release-evidence"), "--output", "unused", "--list"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        rows = [line.split("\t", 1) for line in result.stdout.splitlines()]
        ids = [row[0] for row in rows]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(
            dict(rows)["native-catalog-resource"],
            "python3 tests/native-catalog-resource-regression.py",
        )
        self.assertEqual(
            set(ids),
            {
                "package-tests",
                "manager-tests",
                "suite-tests",
                "lifecycle-admission",
                "health-tests",
                "inc013-tests",
                "registry-mutations",
                "quattro-dry-run",
                "installed-package-contract",
                "installed-source-parity-contract",
                "native-catalog-resource",
                "agents-contract",
                "forward-compat-contract",
                "quattro-runtime",
            },
        )

    def test_release_evidence_host_probes_fail_closed_and_logs_are_redacted(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader("release_evidence", str(path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        for name, command, prefix in module.host_probe_expectations()[0]:
            with self.subTest(probe=name, failure="missing"):
                with patch.object(
                    module.subprocess, "run", side_effect=FileNotFoundError("missing")
                ):
                    self.assertFalse(
                        module.probe_host_identity(name, command, prefix)["valid"]
                    )
            with self.subTest(probe=name, failure="nonzero"):
                result = subprocess.CompletedProcess(command, 1, "", "failed")
                with patch.object(module.subprocess, "run", return_value=result):
                    self.assertFalse(
                        module.probe_host_identity(name, command, prefix)["valid"]
                    )
            with self.subTest(probe=name, failure="unparsable"):
                result = subprocess.CompletedProcess(command, 0, "unexpected\n", "")
                with patch.object(module.subprocess, "run", return_value=result):
                    self.assertFalse(
                        module.probe_host_identity(name, command, prefix)["valid"]
                    )
            with self.subTest(probe=name, failure="trailing-identity"):
                result = subprocess.CompletedProcess(command, 0, prefix + "-wrong\n", "")
                with patch.object(module.subprocess, "run", return_value=result):
                    self.assertFalse(module.probe_host_identity(name, command, prefix)["valid"])
            with self.subTest(probe=name, result="valid"):
                result = subprocess.CompletedProcess(
                    command, 0, prefix + "\n", ""
                )
                with patch.object(module.subprocess, "run", return_value=result):
                    self.assertTrue(
                        module.probe_host_identity(name, command, prefix)["valid"]
                    )

        private_root = "/srv/private/omarchy-source"
        replacements = dict(module.log_replacements([private_root]))
        self.assertEqual(replacements[str(ROOT).encode()], b"<repository>")
        self.assertEqual(replacements[str(Path.home()).encode()], b"<home>")
        self.assertEqual(replacements[private_root.encode()], b"<baseline:1>")

    def test_release_evidence_preflights_clean_exact_git_checkouts(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader(
            "release_evidence_preflight", str(path)
        )
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        with tempfile.TemporaryDirectory(
            prefix="shinigami-baseline-preflight."
        ) as temporary:
            checkout = Path(temporary) / "checkout"
            checkout.mkdir()
            subprocess.run(["git", "init", "-q", str(checkout)], check=True)
            tracked = checkout / "tracked"
            tracked.write_text("baseline\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(checkout), "add", "tracked"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(checkout),
                    "-c",
                    "user.name=Shinigami Test",
                    "-c",
                    "user.email=test.invalid@example.invalid",
                    "commit",
                    "-qm",
                    "baseline",
                ],
                check=True,
            )
            revision = subprocess.run(
                ["git", "-C", str(checkout), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()

            accepted = module.preflight_git_checkout(
                "SHINIGAMI_TEST_BASELINE", str(checkout), revision
            )
            self.assertEqual(accepted["path"], str(checkout.resolve()))
            self.assertEqual(accepted["revision"], revision)
            self.assertEqual(accepted["status"], "clean")
            self.assertRegex(accepted["gitTree"], r"^[0-9a-f]{40}$")
            self.assertRegex(accepted["statusSha256"], r"^[0-9a-f]{64}$")
            self.assertRegex(accepted["workingTreeSha256"], r"^[0-9a-f]{64}$")

            hostile_git_environment = {
                "GIT_ALTERNATE_OBJECT_DIRECTORIES": str(Path(temporary) / "objects"),
                "GIT_CONFIG": str(Path(temporary) / "config"),
                "GIT_CONFIG_COUNT": "1",
                "GIT_CONFIG_KEY_0": "core.fsmonitor",
                "GIT_CONFIG_VALUE_0": "hostile",
                "GIT_DIR": str(Path(temporary) / "hostile.git"),
                "GIT_INDEX_FILE": str(Path(temporary) / "index"),
                "GIT_OBJECT_DIRECTORY": str(Path(temporary) / "objects"),
                "GIT_REPLACE_REF_BASE": "refs/hostile-replacements/",
                "GIT_WORK_TREE": str(Path(temporary) / "hostile-worktree"),
            }
            with patch.dict(os.environ, hostile_git_environment):
                hardened = module.preflight_git_checkout(
                    "SHINIGAMI_TEST_BASELINE", str(checkout), revision
                )
            self.assertEqual(
                module.comparable_identity(hardened),
                module.comparable_identity(accepted),
            )
            self.assertFalse(
                any(name.startswith("GIT_") for name in module.checkout_git_environment())
            )

            tracked.write_text("replacement\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(checkout), "add", "tracked"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(checkout),
                    "-c",
                    "user.name=Shinigami Test",
                    "-c",
                    "user.email=test.invalid@example.invalid",
                    "commit",
                    "-qm",
                    "replacement",
                ],
                check=True,
            )
            replacement_revision = subprocess.run(
                ["git", "-C", str(checkout), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            subprocess.run(
                ["git", "-C", str(checkout), "checkout", "-q", revision], check=True
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(checkout),
                    "replace",
                    revision,
                    replacement_revision,
                ],
                check=True,
            )
            try:
                with self.assertRaisesRegex(ValueError, "replacement objects"):
                    module.preflight_git_checkout(
                        "SHINIGAMI_TEST_BASELINE", str(checkout), revision
                    )
                with self.assertRaisesRegex(ValueError, "replacement objects"):
                    module.capture_git_checkout_identity(checkout)
            finally:
                subprocess.run(
                    ["git", "-C", str(checkout), "replace", "-d", revision],
                    check=True,
                    capture_output=True,
                )

            gate_environment, evidence_preflights = module.prepare_gate_environment(
                {
                    "SHINIGAMI_TEST_BASELINE": "untrusted-alias",
                    **hostile_git_environment,
                },
                [accepted],
            )
            self.assertEqual(
                gate_environment["SHINIGAMI_TEST_BASELINE"], str(checkout.resolve())
            )
            self.assertEqual(
                {
                    name: value
                    for name, value in gate_environment.items()
                    if name.startswith("GIT_")
                },
                {"GIT_NO_REPLACE_OBJECTS": "1"},
            )
            self.assertNotIn("path", evidence_preflights[0])
            self.assertNotIn(str(checkout.resolve()), json.dumps(evidence_preflights))

            helper = ROOT / "tests/lib/baselines.sh"
            shell_preflight = subprocess.run(
                [
                    "bash",
                    "-c",
                    'source "$1"; shinigami_preflight_clean_git_checkout "$2" "$3" test; printf "%s\\n" "$SHINIGAMI_PREFLIGHT_OMARCHY_PATH"',
                    "shinigami-preflight-test",
                    str(helper),
                    str(checkout),
                    revision,
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(shell_preflight.returncode, 0, shell_preflight.stderr)
            self.assertEqual(shell_preflight.stdout.strip(), str(checkout.resolve()))

            linked_checkout = Path(temporary) / "linked-checkout"
            linked_checkout.symlink_to(checkout, target_is_directory=True)
            linked_parent = Path(temporary) / "linked-parent"
            linked_parent.symlink_to(Path(temporary), target_is_directory=True)
            noncanonical_checkout = str(checkout / ".." / checkout.name)
            invalid_cases = (
                ("", revision, "malformed checkout path"),
                ("relative/checkout", revision, "must be absolute"),
                (str(Path(temporary) / "missing"), revision, "is missing"),
                (str(linked_checkout), revision, "symlink component"),
                (
                    str(linked_parent / checkout.name),
                    revision,
                    "symlink component",
                ),
                (noncanonical_checkout, revision, "canonical and unlinked"),
                (str(checkout) + "/", revision, "canonical and unlinked"),
                (str(checkout), "malformed", "malformed expected revision"),
                (str(checkout), "0" * 40, "Git inspection failed"),
            )
            for checkout_path, expected, message in invalid_cases:
                with self.subTest(checkout_path=checkout_path, expected=expected):
                    with self.assertRaisesRegex(ValueError, message):
                        module.preflight_git_checkout(
                            "SHINIGAMI_TEST_BASELINE", checkout_path, expected
                        )

            for checkout_path in (
                str(linked_checkout),
                str(linked_parent / checkout.name),
                noncanonical_checkout,
            ):
                with self.subTest(shell_checkout_path=checkout_path):
                    shell_alias = subprocess.run(
                        [
                            "bash",
                            "-c",
                            'source "$1"; shinigami_preflight_clean_git_checkout "$2" "$3" test',
                            "shinigami-preflight-test",
                            str(helper),
                            checkout_path,
                            revision,
                        ],
                        check=False,
                        capture_output=True,
                        text=True,
                    )
                    self.assertNotEqual(shell_alias.returncode, 0)
                    self.assertRegex(shell_alias.stderr, r"linked|canonical")

            (checkout / "untracked").write_text("dirty\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "checkout is dirty"):
                module.preflight_git_checkout(
                    "SHINIGAMI_TEST_BASELINE", str(checkout), revision
                )
            shell_dirty = subprocess.run(
                [
                    "bash",
                    "-c",
                    'source "$1"; shinigami_preflight_clean_git_checkout "$2" "$3" test',
                    "shinigami-preflight-test",
                    str(helper),
                    str(checkout),
                    revision,
                ],
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(shell_dirty.returncode, 0)
            self.assertIn("checkout is dirty", shell_dirty.stderr)

        with self.assertRaises(ValueError) as missing:
            module.preflight_external_baselines({})
        for environment_name, _manifest in module.EXTERNAL_BASELINES:
            self.assertIn(environment_name, str(missing.exception))

    def test_release_evidence_revalidates_inputs_around_every_gate(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader(
            "release_evidence_identity", str(path)
        )
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        def create_checkout(parent: Path, name: str) -> tuple[Path, str]:
            checkout = parent / name
            checkout.mkdir()
            subprocess.run(["git", "init", "-q", str(checkout)], check=True)
            tracked = checkout / "tracked"
            tracked.write_text(f"{name}\n", encoding="utf-8")
            tracked.chmod(0o644)
            subprocess.run(["git", "-C", str(checkout), "add", "tracked"], check=True)
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(checkout),
                    "-c",
                    "user.name=Shinigami Test",
                    "-c",
                    "user.email=test.invalid@example.invalid",
                    "commit",
                    "-qm",
                    "fixture",
                ],
                check=True,
            )
            revision = subprocess.run(
                ["git", "-C", str(checkout), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            return checkout, revision

        with tempfile.TemporaryDirectory(
            prefix="shinigami-release-identities."
        ) as temporary:
            temporary_path = Path(temporary)
            candidate, _candidate_revision = create_checkout(
                temporary_path, "candidate"
            )
            baseline, baseline_revision = create_checkout(
                temporary_path, "baseline"
            )
            expected_candidate = module.capture_git_checkout_identity(candidate)
            expected_baseline = module.preflight_git_checkout(
                "SHINIGAMI_TEST_BASELINE", str(baseline), baseline_revision
            )
            baselines = [expected_baseline]
            baseline_paths = [str(baseline)]
            environment, _evidence = module.prepare_gate_environment(
                os.environ.copy(), baselines
            )
            self.assertEqual(environment["GIT_NO_REPLACE_OBJECTS"], "1")

            unchanged = module.run_guarded_evidence_gate(
                "unchanged-control",
                (sys.executable, "-c", "pass"),
                temporary_path / "unchanged.log",
                baseline_paths,
                candidate,
                expected_candidate,
                baselines,
                timeout_seconds=2,
                environment=environment,
            )
            self.assertEqual(unchanged["status"], "passed")
            self.assertEqual(
                unchanged["inputValidation"],
                {"status": "passed", "phase": "before-and-after"},
            )

            candidate_tracked = candidate / "tracked"
            candidate_tracked.write_text("replacement\n", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(candidate), "add", "tracked"], check=True
            )
            subprocess.run(
                [
                    "git",
                    "-C",
                    str(candidate),
                    "-c",
                    "user.name=Shinigami Test",
                    "-c",
                    "user.email=test.invalid@example.invalid",
                    "commit",
                    "-qm",
                    "replacement",
                ],
                check=True,
            )
            replacement_revision = subprocess.run(
                ["git", "-C", str(candidate), "rev-parse", "HEAD"],
                check=True,
                capture_output=True,
                text=True,
            ).stdout.strip()
            subprocess.run(
                ["git", "-C", str(candidate), "checkout", "-q", _candidate_revision],
                check=True,
            )
            # Git recreated this fixture file using the caller's umask.
            candidate_tracked.chmod(0o644)
            replacement_program = "\n".join((
                "import subprocess",
                f"repo = {str(candidate)!r}",
                f"original = {_candidate_revision!r}",
                f"replacement = {replacement_revision!r}",
                "subprocess.run(['git', '-C', repo, 'replace', original, replacement], check=True)",
                "try:",
                "    content = subprocess.run(['git', '-C', repo, 'show', 'HEAD:tracked'], check=True, capture_output=True, text=True).stdout",
                "    print(content, end='')",
                "finally:",
                "    subprocess.run(['git', '-C', repo, 'replace', '-d', original], check=True, capture_output=True)",
            ))
            transient_replacement = module.run_guarded_evidence_gate(
                "transient-replacement",
                (sys.executable, "-c", replacement_program),
                temporary_path / "transient-replacement.log",
                baseline_paths,
                candidate,
                expected_candidate,
                baselines,
                timeout_seconds=2,
                environment=environment,
            )
            self.assertEqual(transient_replacement["status"], "passed")
            self.assertEqual(
                (temporary_path / "transient-replacement.log").read_text(
                    encoding="utf-8"
                ),
                "candidate\n",
            )
            self.assertEqual(module.checkout_git(candidate, "replace", "-l"), "")

            untracked = baseline / "untracked"
            untracked.write_text("drift\n", encoding="utf-8")
            gate_marker = temporary_path / "refused-gate-ran"
            refused = module.run_guarded_evidence_gate(
                "baseline-precheck-drift",
                (
                    sys.executable,
                    "-c",
                    f"from pathlib import Path; Path({str(gate_marker)!r}).touch()",
                ),
                temporary_path / "baseline-precheck.log",
                baseline_paths,
                candidate,
                expected_candidate,
                baselines,
                timeout_seconds=2,
                environment=environment,
            )
            self.assertFalse(gate_marker.exists())
            self.assertEqual(refused["status"], "input-drift")
            self.assertEqual(refused["inputValidation"]["phase"], "before")
            untracked.unlink()

            baseline_program = (
                "from pathlib import Path; "
                f"Path({str(baseline / 'tracked')!r}).write_text('changed\\n')"
            )
            baseline_during = module.run_guarded_evidence_gate(
                "baseline-during-gate",
                (sys.executable, "-c", baseline_program),
                temporary_path / "baseline-during.log",
                baseline_paths,
                candidate,
                expected_candidate,
                baselines,
                timeout_seconds=2,
                environment=environment,
            )
            self.assertEqual(baseline_during["status"], "input-drift")
            self.assertEqual(baseline_during["inputValidation"]["phase"], "after")
            (baseline / "tracked").write_text("baseline\n", encoding="utf-8")

            candidate_program = (
                "from pathlib import Path; "
                f"Path({str(candidate / 'tracked')!r}).chmod(0o600)"
            )
            candidate_during = module.run_guarded_evidence_gate(
                "candidate-mode-during-gate",
                (sys.executable, "-c", candidate_program),
                temporary_path / "candidate-during.log",
                baseline_paths,
                candidate,
                expected_candidate,
                baselines,
                timeout_seconds=2,
                environment=environment,
            )
            self.assertEqual(candidate_during["status"], "input-drift")
            self.assertEqual(candidate_during["inputValidation"]["phase"], "after")
            (candidate / "tracked").chmod(0o644)

            module.validate_release_input_identities(
                candidate, expected_candidate, baselines
            )

            (candidate / "tracked").write_text("staged drift\n", encoding="utf-8")
            subprocess.run(
                ["git", "-C", str(candidate), "add", "tracked"], check=True
            )
            with self.assertRaisesRegex(ValueError, "candidate identity drift"):
                module.validate_release_input_identities(
                    candidate, expected_candidate, baselines
                )

    def test_release_evidence_gate_progress_and_timeout_are_bounded(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader(
            "release_evidence_progress", str(path)
        )
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        self.assertEqual(module.GATE_TIMEOUT_SECONDS, 1800)
        release_runbook = (ROOT / "docs/development/release.md").read_text(
            encoding="utf-8"
        )
        self.assertIn(
            "Every evidence gate has a 30-minute process-group timeout.",
            release_runbook,
        )
        self.assertNotIn(
            "Every evidence gate has a 15-minute process-group timeout.",
            release_runbook,
        )

        with tempfile.TemporaryDirectory(
            prefix="shinigami-evidence-progress."
        ) as temporary:
            temporary_path = Path(temporary)
            log_path = temporary_path / "pass.log"
            progress = io.StringIO()
            with contextlib.redirect_stdout(progress):
                result = module.run_evidence_gate(
                    "fixture-pass",
                    (sys.executable, "-c", "print('detailed output')"),
                    log_path,
                    [],
                    timeout_seconds=2,
                )
            lines = progress.getvalue().splitlines()
            self.assertEqual(len(lines), 3)
            self.assertEqual(sum("gate start:" in line for line in lines), 1)
            self.assertEqual(sum("gate result:" in line for line in lines), 1)
            self.assertEqual(sum("gate duration:" in line for line in lines), 1)
            self.assertNotIn("detailed output", progress.getvalue())
            self.assertEqual(log_path.read_text(encoding="utf-8"), "detailed output\n")
            self.assertEqual(result["status"], "passed")
            self.assertEqual(result["exitCode"], 0)
            self.assertFalse(result["timedOut"])

            nonzero_log = temporary_path / "nonzero.log"
            nonzero = module.run_evidence_gate(
                "fixture-nonzero",
                (sys.executable, "-c", "raise SystemExit(7)"),
                nonzero_log,
                [],
                timeout_seconds=2,
            )
            self.assertEqual(nonzero["status"], "failed")
            self.assertEqual(nonzero["exitCode"], 7)
            self.assertFalse(nonzero["timedOut"])

            start_log = temporary_path / "start.log"
            start_error = module.run_evidence_gate(
                "fixture-start-error",
                (str(temporary_path / "missing-command"),),
                start_log,
                [],
            )
            self.assertEqual(start_error["status"], "start-error")
            self.assertIsNone(start_error["exitCode"])
            self.assertEqual(start_error["timeoutSeconds"], 1800)
            self.assertIn("could not start gate", start_log.read_text(encoding="utf-8"))

            timeout_log = temporary_path / "timeout.log"
            timeout_progress = io.StringIO()
            timeout_program = """
import signal
import subprocess
import sys
import time
signal.signal(signal.SIGTERM, signal.SIG_IGN)
child = subprocess.Popen([
    sys.executable,
    "-c",
    "import signal,time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(30)",
])
print(child.pid, flush=True)
time.sleep(30)
"""
            started = time.monotonic()
            with contextlib.redirect_stdout(timeout_progress):
                timeout_result = module.run_evidence_gate(
                    "fixture-timeout",
                    (sys.executable, "-c", timeout_program),
                    timeout_log,
                    [],
                    timeout_seconds=0.1,
                    termination_grace_seconds=0.1,
                )
            self.assertLess(time.monotonic() - started, 2)
            self.assertEqual(len(timeout_progress.getvalue().splitlines()), 3)
            self.assertNotEqual(timeout_result["exitCode"], 0)
            self.assertTrue(timeout_result["timedOut"])
            self.assertEqual(timeout_result["status"], "timed-out")
            self.assertIn("timed-out", timeout_progress.getvalue())
            child_pid = int(timeout_log.read_text(encoding="utf-8").strip())
            child_active = True
            for _attempt in range(50):
                status_path = Path(f"/proc/{child_pid}/stat")
                if not status_path.exists():
                    child_active = False
                    break
                try:
                    fields = status_path.read_text(encoding="utf-8").rsplit(") ", 1)
                except OSError:
                    child_active = False
                    break
                if len(fields) == 2 and fields[1].startswith("Z "):
                    child_active = False
                    break
                time.sleep(0.01)
            self.assertFalse(child_active, "timed-out child survived its process group")

    def test_release_evidence_refuses_reused_or_unsafe_output_paths(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader(
            "release_evidence_outputs", str(path)
        )
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        with tempfile.TemporaryDirectory(
            prefix="shinigami-evidence-outputs."
        ) as temporary:
            temporary_path = Path(temporary)
            log_dir = temporary_path / "logs"
            module.create_fresh_log_directory(log_dir)
            self.assertEqual(log_dir.stat().st_mode & 0o777, 0o700)
            with self.assertRaisesRegex(ValueError, "already exists"):
                module.create_fresh_log_directory(log_dir)

            result = module.run_evidence_gate(
                "fixture-pass",
                (sys.executable, "-c", "print('bounded')"),
                log_dir / "fixture-pass.log",
                [],
                timeout_seconds=2,
            )
            module.validate_log_inventory(log_dir, [result])
            stale = log_dir / "stale.log"
            stale.write_bytes(b"stale\n")
            with self.assertRaisesRegex(ValueError, "stale files"):
                module.validate_log_inventory(log_dir, [result])

            victim = temporary_path / "victim"
            victim.write_bytes(b"preserve\n")
            linked_log = temporary_path / "linked.log"
            linked_log.symlink_to(victim)
            with patch.object(module.subprocess, "Popen") as popen:
                with self.assertRaisesRegex(ValueError, "unsafe or already exists"):
                    module.run_evidence_gate(
                        "fixture-linked",
                        (sys.executable, "-c", "print('must not run')"),
                        linked_log,
                        [],
                        timeout_seconds=2,
                    )
            popen.assert_not_called()
            self.assertEqual(victim.read_bytes(), b"preserve\n")

            existing_log = temporary_path / "existing.log"
            existing_log.write_bytes(b"preserve-existing\n")
            with self.assertRaisesRegex(ValueError, "unsafe or already exists"):
                module.run_evidence_gate(
                    "fixture-existing",
                    (sys.executable, "-c", "print('must not run')"),
                    existing_log,
                    [],
                    timeout_seconds=2,
                )
            self.assertEqual(existing_log.read_bytes(), b"preserve-existing\n")

            linked_output = temporary_path / "evidence.json"
            linked_output.symlink_to(victim)
            with self.assertRaisesRegex(ValueError, "unsafe or already exists"):
                module.write_new_file(linked_output, b"replacement\n")
            self.assertEqual(victim.read_bytes(), b"preserve\n")

    def test_release_evidence_streams_redaction_and_enforces_log_budgets(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader(
            "release_evidence_limits", str(path)
        )
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        with tempfile.TemporaryDirectory(
            prefix="shinigami-evidence-limits."
        ) as temporary:
            temporary_path = Path(temporary)
            private_path = "/srv/private/omarchy-source"
            redacted_log = temporary_path / "redacted.log"
            with patch.object(module, "LOG_READ_CHUNK_BYTES", 3):
                redacted = module.run_evidence_gate(
                    "fixture-redaction",
                    (
                        sys.executable,
                        "-c",
                        f"import os; os.write(1, {private_path.encode()!r})",
                    ),
                    redacted_log,
                    [private_path],
                    timeout_seconds=2,
                )
            self.assertEqual(redacted["status"], "passed")
            self.assertEqual(redacted_log.read_bytes(), b"<baseline:1>")
            self.assertNotIn(private_path.encode(), redacted_log.read_bytes())

            for output_bytes in (63, 64):
                with self.subTest(raw_output_bytes=output_bytes):
                    bounded_log = temporary_path / f"bounded-{output_bytes}.log"
                    bounded = module.run_evidence_gate(
                        f"fixture-bounded-{output_bytes}",
                        (
                            sys.executable,
                            "-c",
                            f"import os; os.write(1, b'x' * {output_bytes})",
                        ),
                        bounded_log,
                        [],
                        timeout_seconds=2,
                        raw_byte_limit=64,
                        log_byte_limit=64,
                    )
                    self.assertEqual(bounded["status"], "passed")
                    self.assertEqual(bounded["rawLogBytes"], output_bytes)
                    self.assertEqual(bounded_log.stat().st_size, output_bytes)

            per_gate_log = temporary_path / "per-gate.log"
            per_gate = module.run_evidence_gate(
                "fixture-per-gate-limit",
                (sys.executable, "-c", "import os; os.write(1, b'x' * 65)"),
                per_gate_log,
                [],
                timeout_seconds=2,
                raw_byte_limit=64,
                log_byte_limit=64,
                termination_grace_seconds=0.1,
            )
            self.assertEqual(per_gate["status"], "output-limit")
            self.assertTrue(per_gate["outputLimitExceeded"])
            self.assertEqual(per_gate["rawLogBytes"], 64)
            self.assertLessEqual(per_gate_log.stat().st_size, 64)

            redacted_limit_log = temporary_path / "redacted-limit.log"
            redacted_limit = module.run_evidence_gate(
                "fixture-redacted-limit",
                (sys.executable, "-c", "import os; os.write(1, b'/x')"),
                redacted_limit_log,
                ["/x"],
                timeout_seconds=2,
                raw_byte_limit=64,
                log_byte_limit=len(b"<baseline:1>") - 1,
                termination_grace_seconds=0.1,
            )
            self.assertEqual(redacted_limit["status"], "output-limit")
            self.assertEqual(redacted_limit["rawLogBytes"], 2)
            self.assertLessEqual(
                redacted_limit_log.stat().st_size, len(b"<baseline:1>") - 1
            )

            budget = module.EvidenceLogBudget(
                total_raw_bytes=10,
                total_redacted_bytes=10,
                per_gate_raw_bytes=6,
                per_gate_redacted_bytes=6,
            )
            first_limits = budget.gate_limits()
            first = module.run_evidence_gate(
                "fixture-total-first",
                (sys.executable, "-c", "import os; os.write(1, b'123456')"),
                temporary_path / "total-first.log",
                [],
                timeout_seconds=2,
                raw_byte_limit=first_limits[0],
                log_byte_limit=first_limits[1],
            )
            self.assertEqual(first["status"], "passed")
            budget.consume(first)
            second_limits = budget.gate_limits()
            self.assertEqual(second_limits, (4, 4))
            second = module.run_evidence_gate(
                "fixture-total-second",
                (sys.executable, "-c", "import os; os.write(1, b'12345')"),
                temporary_path / "total-second.log",
                [],
                timeout_seconds=2,
                raw_byte_limit=second_limits[0],
                log_byte_limit=second_limits[1],
                termination_grace_seconds=0.1,
            )
            self.assertEqual(second["status"], "output-limit")
            budget.consume(second)
            self.assertEqual(budget.gate_limits(), (0, 4))
            exhausted_limits = budget.gate_limits()
            with patch.object(module.subprocess, "Popen") as popen:
                exhausted = module.run_evidence_gate(
                    "fixture-total-raw-exhausted",
                    (sys.executable, "-c", "print('must not run')"),
                    temporary_path / "total-raw-exhausted.log",
                    [],
                    timeout_seconds=2,
                    raw_byte_limit=exhausted_limits[0],
                    log_byte_limit=exhausted_limits[1],
                )
            popen.assert_not_called()
            self.assertEqual(exhausted["status"], "output-limit")

            redacted_budget = module.EvidenceLogBudget(
                total_raw_bytes=10,
                total_redacted_bytes=10,
                per_gate_raw_bytes=10,
                per_gate_redacted_bytes=10,
            )
            redacted_first = module.run_evidence_gate(
                "fixture-total-redacted-first",
                (sys.executable, "-c", "import os; os.write(1, b'123456')"),
                temporary_path / "total-redacted-first.log",
                [],
                timeout_seconds=2,
                raw_byte_limit=10,
                log_byte_limit=10,
            )
            redacted_budget.consume(redacted_first)
            redacted_limits = redacted_budget.gate_limits()
            self.assertEqual(redacted_limits, (4, 4))
            redacted_second = module.run_evidence_gate(
                "fixture-total-redacted-second",
                (sys.executable, "-c", "import os; os.write(1, b'/x')"),
                temporary_path / "total-redacted-second.log",
                ["/x"],
                timeout_seconds=2,
                raw_byte_limit=redacted_limits[0],
                log_byte_limit=redacted_limits[1],
            )
            self.assertEqual(redacted_second["status"], "output-limit")
            redacted_budget.consume(redacted_second)
            self.assertEqual(redacted_budget.gate_limits(), (2, 0))

    def test_release_evidence_accepts_omarchy_dev_as_diagnostic_fallback(self) -> None:
        path = ROOT / "scripts/collect-release-evidence"
        loader = importlib.machinery.SourceFileLoader(
            "release_evidence_fallback", str(path)
        )
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)

        stable = {
            "name": "omarchyPackage",
            "command": ["pacman", "-Q", "omarchy"],
            "exitCode": 1,
            "output": "",
            "valid": False,
        }
        development = {
            "name": "omarchyDevPackage",
            "command": ["pacman", "-Q", "omarchy-dev"],
            "exitCode": 0,
            "output": "omarchy-dev 4.0.0.r1-1",
            "valid": True,
        }
        with patch.object(
            module, "probe_host_identity", side_effect=[stable, development]
        ):
            result = module.probe_omarchy_package()

        self.assertTrue(result["valid"])
        self.assertEqual(result["name"], "omarchyDevPackage")
        self.assertEqual(result["fallbackFor"], "omarchyPackage")
        self.assertFalse(module.release_host_probes_pass([result]))

    def test_dependency_contract_matches_pkgbuild(self) -> None:
        contract = json.loads(
            (ROOT / "contracts/package-runtime-v1.json").read_text(encoding="utf-8")
        )
        srcinfo = (ROOT / "packaging/aur/.SRCINFO").read_text(encoding="utf-8")
        for package in contract["requiredPackages"]:
            self.assertIn(f"\tdepends = {package}", srcinfo)
        for package, purpose in contract["optionalPackages"].items():
            self.assertIn(f"\toptdepends = {package}: {purpose}", srcinfo)
        self.assertEqual(
            set(contract["requiredHostCommands"]),
            {"omarchy-bluetooth-device", "omarchy-bluetooth-power", "omarchy-audio-output-set-default"},
        )
        runtime = (ROOT / "scripts/shinigami_suite/runtime.py").read_text(
            encoding="utf-8"
        )
        for command in contract["requiredHostCommands"]:
            self.assertIn(f'"{command}"', runtime)

    def test_release_archive_rejects_invalid_commit_binding(self) -> None:
        with tempfile.TemporaryDirectory(prefix="shinigami-release-binding.") as temporary:
            for expected, message in (
                ("short", "full lowercase commit id"),
                ("0" * 40, "HEAD mismatch"),
            ):
                with self.subTest(expected=expected):
                    result = subprocess.run(
                        [
                            str(ROOT / "scripts/build-release-archive"),
                            "--expected-commit",
                            expected,
                            "--output-dir",
                            temporary,
                        ],
                        cwd=ROOT,
                        text=True,
                        capture_output=True,
                    )
                    self.assertEqual(result.returncode, 2)
                    self.assertIn(message, result.stderr)

    def test_rehearsal_inventory_rejects_unexpected_paths_and_mode_drift(self) -> None:
        path = ROOT / "scripts/rehearse-aur-package"
        loader = importlib.machinery.SourceFileLoader("aur_rehearsal", str(path))
        spec = importlib.util.spec_from_loader(loader.name, loader)
        self.assertIsNotNone(spec)
        module = importlib.util.module_from_spec(spec)
        loader.exec_module(module)
        files, directories = module.expected_package_inventory()
        with tempfile.TemporaryDirectory(prefix="shinigami-package-inventory.") as temporary:
            extracted = Path(temporary)
            for directory in sorted(directories):
                (extracted / directory).mkdir(parents=True, exist_ok=True)
            for relative, (mode, payload) in files.items():
                target = extracted / relative
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(payload)
                target.chmod(mode)
            module.verify_package_inventory(extracted)

            extra = extracted / "usr/share/shinigami-shell/foreign"
            extra.write_text("foreign\n", encoding="utf-8")
            with self.assertRaisesRegex(RuntimeError, "file inventory drift"):
                module.verify_package_inventory(extracted)
            extra.unlink()

            target = extracted / "usr/bin/shinigami-shell"
            target.chmod(0o644)
            with self.assertRaisesRegex(RuntimeError, "mode/content drift"):
                module.verify_package_inventory(extracted)

    def test_release_archive_is_reproducible_and_complete(self) -> None:
        with tempfile.TemporaryDirectory(prefix="shinigami-release-test.") as temporary:
            result = subprocess.run(
                [
                    str(ROOT / "scripts/build-release-archive"),
                    "--allow-dirty",
                    "--check-reproducible",
                    "--output-dir",
                    temporary,
                ],
                cwd=ROOT,
                text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            output = Path(temporary)
            archive = next(output.glob("*.tar.gz"))
            inventory = json.loads(
                next(output.glob("*.inventory.json")).read_text(encoding="utf-8")
            )
            archive_bytes = archive.read_bytes()
            self.assertEqual(
                hashlib.sha256(archive_bytes).hexdigest(), inventory["sha256"]
            )
            self.assertEqual(archive_bytes[:3], b"\x1f\x8b\x08")
            self.assertEqual(
                archive_bytes[9],
                255,
                "gzip OS header must be independent of the Python host",
            )
            extracted = output / "archive-root"
            with tarfile.open(archive, "r:gz") as payload:
                names = payload.getnames()
                private_home = b"/home/" + b"hancore/"
                for member in payload.getmembers():
                    if not member.isfile():
                        continue
                    stream = payload.extractfile(member)
                    self.assertIsNotNone(stream)
                    self.assertNotIn(
                        private_home,
                        stream.read(),
                        f"release payload exposes a private path: {member.name}",
                    )
                payload.extractall(extracted, filter="data")
            roots = {name.split("/", 1)[0] for name in names}
            self.assertEqual(roots, {f"shinigami-shell-{inventory['version']}"})
            archive_root = extracted / next(iter(roots))
            shipped_license = (archive_root / "LICENSE").read_text(
                encoding="utf-8"
            )
            self.assertTrue(has_complete_nayuki_notice(shipped_license))
            self.assertFalse(
                any(
                    "__pycache__" in name
                    or "docs/audits/" in name
                    or "docs/mockups/" in name
                    or "docs/project-state-" in name
                    or "packaging/aur/" in name
                    for name in names
                )
            )
            manifests = [name for name in names if name.endswith("/manifest.json")]
            suite = json.loads(
                (archive_root / "contracts/plugin-suite-v1.json").read_text()
            )
            self.assertEqual(
                set(manifests),
                {f"{archive_root.name}/{plugin['id']}/manifest.json"
                 for plugin in suite["plugins"]},
            )
            lifecycle_contract = (
                archive_root / "contracts/lifecycle-predecessors-v1.json"
            )
            self.assertTrue(lifecycle_contract.is_file())
            boundary = subprocess.run(
                [
                    str(ROOT / "scripts/check-production-boundary"),
                    "--root",
                    str(archive_root),
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(boundary.returncode, 0, boundary.stderr)


if __name__ == "__main__":
    unittest.main()
