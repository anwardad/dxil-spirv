#!/usr/bin/env python3
import os
import subprocess
import sys
import tempfile

if len(sys.argv) != 3:
    raise SystemExit("usage: test_bounded_descriptor_rejections.py <dxc> <dxil-spirv>")

dxc, converter = sys.argv[1:]
root = os.path.join(os.path.dirname(__file__), "shaders", "bounded-descriptor-reject")
cases = [
    ("nonuniform-texture.hlsl", "texture"),
    ("nonuniform-sampler.hlsl", "sampler"),
]

with tempfile.TemporaryDirectory(prefix="bounded-descriptor-") as temp:
    for filename, resource_kind in cases:
        source = os.path.join(root, filename)
        dxil = os.path.join(temp, filename + ".dxil")
        output = os.path.join(temp, filename + ".spvasm")

        subprocess.run([
            dxc, "-Qstrip_reflect", "-Qstrip_debug", "-Vd",
            "-T", "ps_6_6", "-Fo", dxil, source,
        ], check=True)

        result = subprocess.run([
            converter, "--output", output, dxil,
            "--asm", "--glsl", "--validate",
            "--bindless", "--ssbo-uav", "--ssbo-srv",
            "--bounded-descriptor-heap",
        ], text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

        expected = "Bounded descriptor heap mode cannot lower this non-uniform resource type."
        if result.returncode == 0 or expected not in result.stdout:
            sys.stderr.write("Expected bounded-mode rejection for %s access.\n" % resource_kind)
            sys.stderr.write(result.stdout)
            raise SystemExit(1)

        print("Correctly rejected divergent %s descriptor access." % resource_kind)
