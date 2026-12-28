float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[0];
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return texture.SampleLevel(sampler, uv, 0.0);
}
