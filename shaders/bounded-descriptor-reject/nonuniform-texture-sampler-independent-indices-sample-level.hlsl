float4 main(float2 uv : TEXCOORD0, nointerpolation uint texture_index : TEXCOORD1, nointerpolation uint sampler_index : TEXCOORD2) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(texture_index)];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(sampler_index)];
    return texture.SampleLevel(sampler, uv, 0.0);
}
