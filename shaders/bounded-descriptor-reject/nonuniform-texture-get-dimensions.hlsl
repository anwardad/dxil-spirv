float4 main(float2 uv : TEXCOORD0, nointerpolation uint descriptor_index : TEXCOORD1) : SV_Target
{
    Texture2D<float4> texture = ResourceDescriptorHeap[NonUniformResourceIndex(descriptor_index)];
    uint width, height;
    texture.GetDimensions(width, height);
    return float4((float)width, (float)height, uv.x, 1.0);
}
