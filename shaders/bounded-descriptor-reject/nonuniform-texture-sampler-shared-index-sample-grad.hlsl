float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.SampleGrad(sampler, uv, float2(0.01, 0.0), float2(0.0, 0.01), int2(1, -1));
}
