Texture2D<float4> main_texture = ResourceDescriptorHeap[0];

float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    SamplerState sampler = SamplerDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    return main_texture.Sample(sampler, uv);
}
