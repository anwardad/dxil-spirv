#!/usr/bin/env python3
import os
import subprocess
import sys
import tempfile

if len(sys.argv) != 3:
    raise SystemExit("usage: test_bounded_descriptor_rejections.py <dxc> <dxil-spirv>")

dxc, converter = sys.argv[1:]
root = os.path.join(os.path.dirname(__file__), "shaders")


def compile_case(temp, filename, expect_success, resource_kind, success_description=None, expect_sampling_only=False, source_dir=None, expect_switch=None, expect_loop=None, expect_grad=None, expect_bias_scale=False, expect_fetch=False, expect_write=False, expect_query=False, expect_phi=True, expect_atomic=None, expect_error=None, expect_lod_query=False, expect_array_lengths=None, expect_atomic_count=None, expect_clamp=False, expect_select=False, expect_switch_case_count=None, expect_sample_count=None, expect_explicit_grad_count=None, expect_gather_count=None, expect_lod_sample_count=None, expect_dref_lod_count=None, expect_dref_grad_count=None, expect_dref_gather_count=None, expect_lod_query_count=None):
    source_dir = source_dir or ("bounded-descriptor" if expect_success else "bounded-descriptor-reject")
    source = os.path.join(root, source_dir, filename)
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

    if expect_success:
        if result.returncode != 0:
            sys.stderr.write("Expected bounded-mode acceptance for %s access.\n" % resource_kind)
            sys.stderr.write(result.stdout)
            raise SystemExit(1)
        print("Correctly accepted %s descriptor access." % (success_description or ("wave-uniform " + resource_kind)))
        if (expect_switch is not None or expect_loop is not None or expect_array_lengths or
                expect_atomic or expect_atomic_count is not None or expect_clamp or expect_select or
                expect_explicit_grad_count is not None or expect_gather_count is not None or
                expect_lod_sample_count is not None or expect_dref_lod_count is not None or
                expect_dref_grad_count is not None or expect_dref_gather_count is not None or
                expect_lod_query_count is not None):
            with open(output, "r", encoding="utf-8") as assembly_file:
                assembly = assembly_file.read()
            if expect_array_lengths:
                # SPIR-V assembly refers to result types by numeric IDs (for
                # example, "%5"), not necessarily friendly names such as
                # "%uint". Resolve integer type IDs before reading array-size
                # constants so this check is independent of ID spelling.
                integer_type_ids = set()
                for line in assembly.splitlines():
                    parts = line.split()
                    if len(parts) >= 4 and parts[1:3] == ["=", "OpTypeInt"]:
                        integer_type_ids.add(parts[0])

                constants = {}
                for line in assembly.splitlines():
                    parts = line.split()
                    if (len(parts) >= 5 and parts[1:3] == ["=", "OpConstant"]
                            and parts[3] in integer_type_ids):
                        try:
                            constants[parts[0]] = int(parts[4], 0)
                        except ValueError:
                            pass

                array_lengths = set()
                for line in assembly.splitlines():
                    parts = line.split()
                    if len(parts) >= 5 and parts[1:3] == ["=", "OpTypeArray"]:
                        length_id = parts[-1]
                        if length_id in constants:
                            array_lengths.add(constants[length_id])

                missing = set(expect_array_lengths) - array_lengths
                if missing:
                    sys.stderr.write("Expected bounded descriptor array lengths %s in %s; found %s.\n" %
                            (sorted(missing), filename, sorted(array_lengths)))
                    sys.stderr.write("SPIR-V array declarations:\n")
                    for line in assembly.splitlines():
                        if "OpTypeArray" in line or "OpTypeRuntimeArray" in line:
                            sys.stderr.write(line + "\n")
                    sys.stderr.write("SPIR-V integer constants:\n")
                    for line in assembly.splitlines():
                        if " = OpConstant " in line:
                            sys.stderr.write(line + "\n")
                    raise SystemExit(1)
            if expect_switch is not None:
                has_switch = "OpSwitch" in assembly
                if has_switch != expect_switch:
                    sys.stderr.write("Unexpected bounded sampling control-flow lowering for %s.\n" % filename)
                    raise SystemExit(1)
                if expect_switch and expect_phi and "OpPhi" not in assembly:
                    sys.stderr.write("Expected OpPhi result merge for bounded sampling case %s.\n" % filename)
                    raise SystemExit(1)
            if expect_switch_case_count is not None:
                switch_lines = [line for line in assembly.splitlines() if "OpSwitch " in line]
                switch_case_count = 0
                for line in switch_lines:
                    parts = line.split()
                    # OpSwitch has three fixed operands: opcode, selector,
                    # and default label. Every remaining pair is a literal
                    # case value and its target label (including no default
                    # entry, because the default target is separate).
                    operand_count = len(parts) - 3
                    if operand_count < 0 or operand_count % 2:
                        sys.stderr.write("Malformed OpSwitch instruction in %s: %s\n" %
                                (filename, line))
                        raise SystemExit(1)
                    switch_case_count += operand_count // 2
                if switch_case_count != expect_switch_case_count:
                    sys.stderr.write("Expected %u bounded switch cases in %s; found %u.\n" %
                            (expect_switch_case_count, filename, switch_case_count))
                    raise SystemExit(1)
            if expect_sample_count is not None:
                sample_count = sum(1 for line in assembly.splitlines()
                        if "OpImageSampleExplicitLod " in line or "OpImageSampleImplicitLod " in line)
                if sample_count != expect_sample_count:
                    sys.stderr.write("Expected %u bounded sample operations in %s; found %u.\n" %
                            (expect_sample_count, filename, sample_count))
                    raise SystemExit(1)
            if expect_explicit_grad_count is not None:
                explicit_grad_count = sum(1 for line in assembly.splitlines()
                        if "OpImageSampleExplicitLod " in line and " Grad " in line)
                if explicit_grad_count != expect_explicit_grad_count:
                    sys.stderr.write("Expected %u explicit-gradient sample operations in %s; found %u.\n" %
                            (expect_explicit_grad_count, filename, explicit_grad_count))
                    raise SystemExit(1)
            if expect_lod_sample_count is not None:
                lod_sample_count = sum(1 for line in assembly.splitlines()
                        if "OpImageSampleExplicitLod " in line and " Lod " in line)
                if lod_sample_count != expect_lod_sample_count:
                    sys.stderr.write("Expected %u explicit-LOD sample operations in %s; found %u.\n" %
                            (expect_lod_sample_count, filename, lod_sample_count))
                    raise SystemExit(1)
            if expect_dref_gather_count is not None:
                dref_gather_count = sum(1 for line in assembly.splitlines()
                        if "OpImageDrefGather " in line)
                if dref_gather_count != expect_dref_gather_count:
                    sys.stderr.write("Expected %u bounded comparison gather operations in %s; found %u.\n" %
                            (expect_dref_gather_count, filename, dref_gather_count))
                    raise SystemExit(1)
            if expect_dref_grad_count is not None:
                dref_grad_count = sum(1 for line in assembly.splitlines()
                        if "OpImageSampleDrefExplicitLod " in line and " Grad " in line)
                if dref_grad_count != expect_dref_grad_count:
                    sys.stderr.write("Expected %u explicit-gradient depth-compare samples in %s; found %u.\n" %
                            (expect_dref_grad_count, filename, dref_grad_count))
                    raise SystemExit(1)
            if expect_dref_lod_count is not None:
                dref_lod_count = sum(1 for line in assembly.splitlines()
                        if "OpImageSampleDrefExplicitLod " in line and " Lod " in line)
                if dref_lod_count != expect_dref_lod_count:
                    sys.stderr.write("Expected %u explicit-LOD depth-compare samples in %s; found %u.\n" %
                            (expect_dref_lod_count, filename, dref_lod_count))
                    raise SystemExit(1)
            if expect_gather_count is not None:
                gather_count = sum(1 for line in assembly.splitlines()
                        if "OpImageGather " in line)
                if gather_count != expect_gather_count:
                    sys.stderr.write("Expected %u bounded gather operations in %s; found %u.\n" %
                            (expect_gather_count, filename, gather_count))
                    raise SystemExit(1)
            if expect_loop is not None:
                has_loop = "OpLoopMerge" in assembly
                if has_loop != expect_loop:
                    sys.stderr.write("Unexpected loop structure for bounded sampling case %s.\n" % filename)
                    raise SystemExit(1)
            if expect_grad is not None:
                sample_lines = [line for line in assembly.splitlines()
                                if "OpImageSampleExplicitLod" in line or "OpImageSampleDrefExplicitLod" in line]
                has_explicit_grad = any(" Grad " in line for line in sample_lines)
                if has_explicit_grad != expect_grad:
                    sys.stderr.write("Unexpected explicit-gradient lowering for bounded sampling case %s.\n" % filename)
                    raise SystemExit(1)
                if expect_grad and ("OpImageSampleImplicitLod" in assembly or "OpImageSampleDrefImplicitLod" in assembly):
                    sys.stderr.write("Implicit-LOD sample remained inside bounded dispatch for %s.\n" % filename)
                    raise SystemExit(1)
                if expect_grad and ("OpDPdx" not in assembly or "OpDPdy" not in assembly):
                    sys.stderr.write("Expected derivatives to be calculated before bounded dispatch for %s.\n" % filename)
                    raise SystemExit(1)
            if expect_bias_scale and ("Exp2" not in assembly or "OpVectorTimesScalar" not in assembly):
                sys.stderr.write("Expected SampleBias gradient scaling in bounded sampling case %s.\n" % filename)
                raise SystemExit(1)
            if expect_fetch and "OpImageFetch" not in assembly:
                sys.stderr.write("Expected OpImageFetch in bounded TextureLoad case %s.\n" % filename)
                raise SystemExit(1)
            if expect_write and "OpImageWrite" not in assembly:
                sys.stderr.write("Expected OpImageWrite in bounded TextureStore case %s.\n" % filename)
                raise SystemExit(1)
            if expect_atomic and expect_atomic not in assembly:
                sys.stderr.write("Expected %s in bounded atomic case %s.\n" % (expect_atomic, filename))
                raise SystemExit(1)
            if expect_atomic_count is not None and assembly.count(expect_atomic or "OpAtomicIAdd") < expect_atomic_count:
                sys.stderr.write("Expected at least %u %s operations in bounded atomic case %s; found %u.\n" %
                        (expect_atomic_count, expect_atomic or "OpAtomicIAdd", filename,
                         assembly.count(expect_atomic or "OpAtomicIAdd")))
                raise SystemExit(1)
            if expect_clamp and "UMin" not in assembly:
                # The disassembler spells the GLSL.std.450 unsigned minimum
                # as an OpExtInst with the instruction name "UMin", not
                # as a core instruction named "OpUMin".
                sys.stderr.write("Expected GLSL.std.450 UMin to clamp the bounded descriptor index in %s.\n" % filename)
                raise SystemExit(1)
            if expect_select and "OpSelect" not in assembly:
                sys.stderr.write("Expected OpSelect pointer selection in bounded SSBO case %s.\n" % filename)
                raise SystemExit(1)
            if expect_query and "OpImageQuerySizeLod" not in assembly:
                sys.stderr.write("Expected OpImageQuerySizeLod in bounded GetDimensions case %s.\n" % filename)
                raise SystemExit(1)
            if expect_lod_query and assembly.count("OpImageQueryLod") < 12:
                sys.stderr.write("Expected 12 bounded OpImageQueryLod operations in case %s.\n" % filename)
                raise SystemExit(1)
            if expect_lod_query_count is not None:
                lod_query_count = assembly.count("OpImageQueryLod")
                if lod_query_count != expect_lod_query_count:
                    sys.stderr.write("Expected %u bounded OpImageQueryLod operations in case %s; found %u.\n" %
                            (expect_lod_query_count, filename, lod_query_count))
                    raise SystemExit(1)
    else:
        expected = expect_error or "Bounded descriptor heap mode cannot lower this non-uniform resource type."
        sampling_only = "Bounded descriptor handle is sampling-only."
        if result.returncode == 0 or expected not in result.stdout or (expect_sampling_only and sampling_only not in result.stdout) or (not expect_sampling_only and sampling_only in result.stdout):
            sys.stderr.write("Unexpected bounded-mode rejection or SampleLevel classification for divergent %s access.\n" % resource_kind)
            sys.stderr.write(result.stdout)
            raise SystemExit(1)
        print("Correctly rejected divergent %s descriptor access." % resource_kind)


with tempfile.TemporaryDirectory(prefix="bounded-descriptor-") as temp:
    compile_case(temp, "uniform-texture-sampler.bindless.bounded.sm66.frag", True, "texture and sampler")
    compile_case(temp, "uniform-texture-sampler-explicit-nonuniform.bindless.bounded.sm66.frag", True, "explicitly marked wave-uniform texture and sampler")
    compile_case(temp, "raw-buffer-heap.ssbo.bindless.bounded.sm66.frag", True, "SSBO", "divergent SSBO pointer selection and atomic add", expect_atomic="OpAtomicIAdd", expect_select=True)
    compile_case(temp, "nonuniform-ssbo-counter.hlsl", True, "SSBO UAV counter", "divergent structured-buffer atomic counter operations", source_dir="bounded-descriptor-reject", expect_atomic="OpAtomicIAdd", expect_switch=True, expect_switch_case_count=42, expect_array_lengths=(15,))
    compile_case(temp, "nonuniform-structured-buffer-load-store.hlsl", True, "structured-buffer SRV/UAV", "divergent structured-buffer SRV load and UAV store dispatch", source_dir="bounded-descriptor-reject", expect_switch=True, expect_switch_case_count=28, expect_array_lengths=(15,))
    compile_case(temp, "nonuniform-cbv.hlsl", True, "CBV", "divergent constant-buffer descriptor loads", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15,))
    compile_case(temp, "nonuniform-texture.hlsl", True, "texture", "divergent implicit-LOD Sample texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True)
    compile_case(temp, "nonuniform-sampler.hlsl", True, "sampler", "divergent implicit-LOD Sample sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True)
    compile_case(temp, "nonuniform-texture-sample-level.hlsl", True, "SampleLevel texture", "divergent SampleLevel texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-load.hlsl", True, "TextureLoad texture", "divergent TextureLoad image-fetch fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_fetch=True)
    compile_case(temp, "nonuniform-texture-store.hlsl", True, "TextureStore texture", "divergent TextureStore write fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_write=True, expect_phi=False)
    compile_case(temp, "nonuniform-texture-atomic-add.hlsl", True, "Texture atomic", "divergent Texture2D InterlockedAdd fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicIAdd")
    compile_case(temp, "nonuniform-texture-atomic-cmpxchg.hlsl", True, "Texture compare-exchange", "divergent Texture2D InterlockedCompareExchange fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicCompareExchange")
    compile_case(temp, "nonuniform-texture-atomic-exchange.hlsl", True, "Texture atomic exchange", "divergent Texture2D InterlockedExchange fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicExchange")
    compile_case(temp, "nonuniform-texture-atomic-and.hlsl", True, "Texture atomic AND", "divergent Texture2D InterlockedAnd fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicAnd")
    compile_case(temp, "nonuniform-texture-atomic-or.hlsl", True, "Texture atomic OR", "divergent Texture2D InterlockedOr fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicOr")
    compile_case(temp, "nonuniform-texture-atomic-xor.hlsl", True, "Texture atomic XOR", "divergent Texture2D InterlockedXor fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicXor")
    compile_case(temp, "nonuniform-texture-atomic-smin.hlsl", True, "Texture signed atomic min", "divergent Texture2D InterlockedMin signed fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicSMin")
    compile_case(temp, "nonuniform-texture-atomic-smax.hlsl", True, "Texture signed atomic max", "divergent Texture2D InterlockedMax signed fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicSMax")
    compile_case(temp, "nonuniform-texture-atomic-umin.hlsl", True, "Texture unsigned atomic min", "divergent Texture2D InterlockedMin unsigned fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicUMin")
    compile_case(temp, "nonuniform-texture-atomic-umax.hlsl", True, "Texture unsigned atomic max", "divergent Texture2D InterlockedMax unsigned fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicUMax")
    compile_case(temp, "nonuniform-texture-atomic-add-2d-array.hlsl", True, "Texture2DArray atomic", "divergent Texture2DArray InterlockedAdd fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicIAdd")
    compile_case(temp, "nonuniform-texture-atomic-add-3d.hlsl", True, "Texture3D atomic", "divergent Texture3D InterlockedAdd fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_atomic="OpAtomicIAdd")
    compile_case(temp, "nonuniform-texture-sampler-shared-index.hlsl", True, "shared-index texture and sampler", "shared-index divergent texture and sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_array_lengths=(15, 12), expect_clamp=True)
    compile_case(temp, "nonuniform-texture-sampler-shared-index-sample-grad.hlsl", True, "shared-index SampleGrad", "shared-index divergent SampleGrad fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-sampler-shared-index-gather.hlsl", True, "shared-index TextureGather", "shared-index divergent TextureGather fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-sampler-calculate-lod.hlsl", True, "CalculateLOD", "shared-index divergent CalculateLOD fallback", source_dir="bounded-descriptor-reject", expect_lod_query=True)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices.hlsl", True, "independent texture and sampler indices", "independent divergent texture and sampler Sample fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_sample_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-grad.hlsl", True, "independent SampleGrad texture and sampler indices", "independent divergent texture and sampler SampleGrad fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_sample_count=180, expect_explicit_grad_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-gather.hlsl", True, "independent TextureGather texture and sampler indices", "independent divergent texture and sampler Gather fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_gather_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-gather-cmp.hlsl", True, "independent TextureGatherCmp texture and sampler indices", "independent divergent texture and sampler GatherCmp fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_dref_gather_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-calculate-lod.hlsl", True, "independent CalculateLOD texture and sampler indices", "independent divergent texture and sampler CalculateLOD fallback", source_dir="bounded-descriptor-reject", expect_array_lengths=(15, 12), expect_lod_query_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-level.hlsl", True, "independent SampleLevel texture and sampler indices", "independent divergent texture and sampler SampleLevel fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_sample_count=180, expect_lod_sample_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-bias.hlsl", True, "independent SampleBias texture and sampler indices", "independent divergent texture and sampler SampleBias fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_sample_count=180, expect_explicit_grad_count=180, expect_bias_scale=True)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-cmp-level-zero.hlsl", True, "independent SampleCmpLevelZero texture and sampler indices", "independent divergent texture and sampler SampleCmpLevelZero fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_dref_lod_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-cmp.hlsl", True, "independent SampleCmp texture and sampler indices", "independent divergent texture and sampler SampleCmp fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_dref_grad_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-cmp-bias.hlsl", True, "independent SampleCmpBias texture and sampler indices", "independent divergent texture and sampler SampleCmpBias fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_bias_scale=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_dref_grad_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-cmp-level.hlsl", True, "independent SampleCmpLevel texture and sampler indices", "independent divergent texture and sampler SampleCmpLevel fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_dref_lod_count=180)
    compile_case(temp, "nonuniform-texture-sampler-independent-indices-sample-cmp-grad.hlsl", True, "independent SampleCmpGrad texture and sampler indices", "independent divergent texture and sampler SampleCmpGrad fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_array_lengths=(15, 12), expect_switch_case_count=179, expect_dref_grad_count=180)
    compile_case(temp, "nonuniform-texture-get-dimensions.hlsl", True, "GetDimensions texture", "divergent GetDimensions query fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_query=True)
    compile_case(temp, "nonuniform-sampler-sample-level.hlsl", True, "SampleLevel sampler", "divergent SampleLevel sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-sample-level-selection.hlsl", True, "SampleLevel selection header", "bounded SampleLevel dispatch inside a selection header", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-sample-level-do-while.hlsl", True, "SampleLevel loop header", "bounded SampleLevel dispatch inside a do-while loop header", source_dir="bounded-descriptor-reject", expect_switch=True, expect_loop=True)
    compile_case(temp, "nonuniform-texture-sample-bias.hlsl", True, "SampleBias texture", "divergent SampleBias texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_bias_scale=True)
    compile_case(temp, "nonuniform-sampler-sample-bias.hlsl", True, "SampleBias sampler", "divergent SampleBias sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_bias_scale=True)
    compile_case(temp, "nonuniform-texture-sample-grad.hlsl", True, "SampleGrad texture", "divergent SampleGrad texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-sampler-sample-grad.hlsl", True, "SampleGrad sampler", "divergent SampleGrad sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-sample-cmp.hlsl", True, "SampleCmp texture", "divergent SampleCmp texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True)
    compile_case(temp, "nonuniform-sampler-sample-cmp.hlsl", True, "SampleCmp sampler", "divergent SampleCmp sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True)
    compile_case(temp, "nonuniform-texture-sample-cmp-bias.hlsl", True, "SampleCmpBias texture", "divergent SampleCmpBias texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_bias_scale=True)
    compile_case(temp, "nonuniform-sampler-sample-cmp-bias.hlsl", True, "SampleCmpBias sampler", "divergent SampleCmpBias sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True, expect_grad=True, expect_bias_scale=True)
    compile_case(temp, "nonuniform-texture-sample-cmp-level-zero.hlsl", True, "SampleCmpLevelZero texture", "divergent SampleCmpLevelZero texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-sampler-sample-cmp-level-zero.hlsl", True, "SampleCmpLevelZero sampler", "divergent SampleCmpLevelZero sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-sample-cmp-grad.hlsl", True, "SampleCmpGrad texture", "divergent SampleCmpGrad texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-sampler-sample-cmp-grad.hlsl", True, "SampleCmpGrad sampler", "divergent SampleCmpGrad sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-gather.hlsl", True, "TextureGather texture", "divergent TextureGather texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-sampler-gather.hlsl", True, "TextureGather sampler", "divergent TextureGather sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-texture-gather-cmp.hlsl", True, "TextureGatherCmp texture", "divergent TextureGatherCmp texture fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
    compile_case(temp, "nonuniform-sampler-gather-cmp.hlsl", True, "TextureGatherCmp sampler", "divergent TextureGatherCmp sampler fallback", source_dir="bounded-descriptor-reject", expect_switch=True)
